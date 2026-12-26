"""The covered steps on a table: join, group-by with an aggregation, a column
rewrite, claim.

Pure functions. Each takes tables as they stand and gives the new table with
the nodes that record the step. A step outside the rules raises and records
nothing.
"""

from collections.abc import Sequence

import polars as pl

from epiform.engine import ids, nodes
from epiform.engine.errors import (
    MeaningError,
    UncoveredOperationError,
    UndeclaredIdOperationError,
)
from epiform.kb import core as kb_core
from epiform.kinds.frame import checks, reduce, shapes
from epiform.kinds.frame.meaning import DfMeaning
from epiform.kinds.frame.outcome import Outcome


def _columns(frame: pl.DataFrame) -> tuple[nodes.Column, ...]:
    return tuple(nodes.Column(name, str(dtype)) for name, dtype in frame.schema.items())


def _check(operation: nodes.Operation, spec_property: str, name: str, count: int) -> nodes.Check:
    return nodes.Check(operation.iri, spec_property, name, "fail" if count else "pass", count)


def join(
    run: str,
    left: Outcome,
    right: Outcome,
    left_on: Sequence[str],
    right_on: Sequence[str],
    how: str,
) -> Outcome:
    """Left-join a table to a lookup table.

    Two facts are checked on the data and recorded on the join, pass or
    fail, with a count: the right table has one row per key and no missing
    key (spec P2), and every left key is found on the right (spec P3). A
    failed check does not stop the run; it is in the record for the
    certificate.

    Parameters
    ----------
    run : str
        The run's identifier, for example
        ``"urn:epiform:run:tx2gene-demo:a1-good"``.
    left, right : Outcome
        The two tables. ``right`` is the lookup.
    left_on, right_on : sequence of str
        The join columns, for example ``["tx_id"]`` and ``["transcript_id"]``.
    how : str
        The join type as written. Only ``"left"`` is covered.

    Returns
    -------
    Outcome
        The joined table. Its record is the operation, the table and the
        two checks.

    Raises
    ------
    UncoveredOperationError
        If ``how`` is not ``"left"``, or the join is outside the shape rules
        (see `shapes.left_join`).
    """
    if how != "left":
        raise UncoveredOperationError(f"a {how} join is not covered; only a left join is")
    shape = shapes.left_join(left.shape, right.shape, left_on, right_on)
    params = ids.canonical(
        {"how": how, "left_on": list(left_on), "right_on": list(right_on)})
    operation = nodes.Operation(
        run, "join", params, (("left", left.table.iri), ("right", right.table.iri)))
    data = left.data.join(
        right.data, left_on=list(left_on), right_on=list(right_on), how="left")
    table = nodes.Table(operation.hash, _columns(data))
    lookup = _check(operation, "P2", "right-key-unique-and-non-null",
                    checks.bad_lookup_keys(right.data, tuple(right_on)))
    found = _check(operation, "P3", "left-keys-found-in-right",
                   checks.keys_not_found(left.data, tuple(left_on), right.data, tuple(right_on)))
    return Outcome(data, table, shape, (operation, table, lookup, found))


def group_by_agg(run: str, table: Outcome, by: Sequence[str], aggs: Sequence[pl.Expr]) -> Outcome:
    """Group a table and aggregate one column.

    Parameters
    ----------
    run : str
        The run's identifier.
    table : Outcome
        The table.
    by : sequence of str
        The grouping columns, in the order written, for example
        ``["sample", "gene_id"]``.
    aggs : sequence of pl.Expr
        Exactly one aggregation: the sum or the mean of a value column, for
        example ``[pl.col("tpm").sum()]``.

    Returns
    -------
    Outcome
        One row per group, with the grouping columns then the result
        column. Its record is the operation and the table.

    Raises
    ------
    UncoveredOperationError
        If there is not exactly one aggregation, it is not a sum or a mean
        of one column, or the step is outside the shape rules (see
        `shapes.group_by`).
    """
    if len(aggs) != 1:
        raise UncoveredOperationError("a group-by with exactly one aggregation is covered")
    reduced = reduce.aggregation(aggs[0])
    shape = shapes.group_by(table.shape, by, reduced.column, reduced.output)
    params = ids.canonical({
        "by": list(by),
        "aggs": [{"output": reduced.output, "function": reduced.function,
                  "column": reduced.column}],
    })
    operation = nodes.Operation(
        run, "group_by_agg", params, (("table", table.table.iri),),
        polars_expr=ids.canonical([reduced.tree]))
    data = table.data.group_by(list(by), maintain_order=True).agg(aggs[0])
    result = nodes.Table(operation.hash, _columns(data))
    return Outcome(data, result, shape, (operation, result))


def claim(
    run: str, core: kb_core.Core, table: Outcome, meaning: DfMeaning
) -> tuple[nodes.Node, ...]:
    """State what a table is claimed to mean. The claim is what Lean must prove.

    Nothing is checked on the data.

    Parameters
    ----------
    run : str
        The run's identifier.
    core : kb_core.Core
        The core release.
    table : Outcome
        The table the claim is about.
    meaning : DfMeaning
        The claimed meaning, for example a ``"GeneQuant"`` of release 38.

    Returns
    -------
    tuple of nodes.Node
        The claim, then its meaning.

    Raises
    ------
    MeaningError
        If core has no such kind, the roles are not the kind's roles, or a
        role names a column the table does not have.
    """
    kind = kb_core.kind(core, meaning.kind)
    if kind is None:
        raise MeaningError(f"core has no meaning kind {meaning.kind}")
    expected = {r.name for r in kind.key_roles} | set(kind.value_roles)
    if set(meaning.roles) != expected:
        raise MeaningError(
            f"{meaning.kind} has roles {sorted(expected)}, not {sorted(meaning.roles)}")
    absent = sorted(set(meaning.roles.values()) - set(table.data.columns))
    if absent:
        raise MeaningError(f"the table has no columns {absent}")
    node = meaning.node()
    return (nodes.Claim(run, table.table.iri, node.iri), node)


def with_columns(run: str, table: Outcome, exprs: Sequence[pl.Expr]) -> Outcome:
    """Rewrite one value column in place by a covered function.

    An expression that reads an ID column and does more than pass it
    through is an undeclared operation on an ID column (spec P9); that is
    reported first, since it is the more specific fault.

    Parameters
    ----------
    run : str
        The run's identifier.
    table : Outcome
        The table.
    exprs : sequence of pl.Expr
        Exactly one expression: ``pl.col(c).log1p()`` for a value column
        ``c``, for example ``[pl.col("tpm").log1p()]``.

    Returns
    -------
    Outcome
        The table with that column rewritten; keys, rows and the other
        columns are as before. Its record is the operation and the table.

    Raises
    ------
    UndeclaredIdOperationError
        If an expression rewrites an ID column.
    UncoveredOperationError
        If there is not exactly one expression, it is not a covered
        rewrite (see `reduce.rewrite`), or its column is not a value column.
    """
    for expr in exprs:
        for column in reduce.rewritten_columns(expr):
            if column in table.shape.ids:
                raise UndeclaredIdOperationError(column)
    if len(exprs) != 1:
        raise UncoveredOperationError("with_columns with exactly one expression is covered")
    reduced = reduce.rewrite(exprs[0])
    if reduced.column not in shapes.leaves(table.shape.value):
        raise UncoveredOperationError(f"{reduced.column} is not a value column")
    params = ids.canonical({"exprs": [{
        "output": reduced.output, "function": reduced.function, "column": reduced.column}]})
    operation = nodes.Operation(
        run, "with_columns", params, (("table", table.table.iri),),
        polars_expr=ids.canonical([reduced.tree]))
    data = table.data.with_columns(exprs[0])
    result = nodes.Table(operation.hash, _columns(data))
    return Outcome(data, result, table.shape, (operation, result))
