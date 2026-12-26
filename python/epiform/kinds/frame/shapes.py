"""Where each column of a table sits: in its key or in its value.

Lean's tables have a key type and a value type, each a product. A notebook
speaks of column names. A `Shape` links the two, and the rules here say how a
step changes it (``docs/interfaces.md``, section 4). The rules also decide
whether a step is covered: a step outside them raises
`UncoveredOperationError`.

Shapes are not written to the run record. They are recomputed from it by
whoever needs them, with these same functions.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from epiform.engine.errors import UncoveredOperationError
from epiform.kb.core import MeaningKind

type Tree = str | tuple[Tree, Tree]
"""A column name, or a pair of trees. ``("sample", "tx_id")`` is the key of a
table keyed by sample and transcript."""


@dataclass(frozen=True)
class Shape:
    """The key and value shapes of a table.

    Attributes
    ----------
    key : Tree
        The key columns, for example ``("sample", "tx_id")``.
    value : Tree
        The value columns, for example ``"tpm"``.
    ids : frozenset of str
        The columns that hold IDs of an ID system core knows, for example
        ``frozenset({"tx_id"})``.
    """

    key: Tree
    value: Tree
    ids: frozenset[str] = frozenset()


def list_shape(columns: Sequence[str]) -> Tree:
    """Read a list of columns as a shape: the first paired with the rest.

    Parameters
    ----------
    columns : sequence of str
        At least one column name.

    Returns
    -------
    Tree
        The shape, nested to the right as Lean's ``A × B × C`` is.

    Examples
    --------
    >>> list_shape(["sample"])
    'sample'
    >>> list_shape(["a", "b", "c"])
    ('a', ('b', 'c'))
    """
    if len(columns) == 1:
        return columns[0]
    return (columns[0], list_shape(columns[1:]))


def leaves(tree: Tree) -> tuple[str, ...]:
    """List the columns of a shape, left to right.

    Parameters
    ----------
    tree : Tree
        A shape.

    Returns
    -------
    tuple of str
        Its column names.

    Examples
    --------
    >>> leaves(("a", ("b", "c")))
    ('a', 'b', 'c')
    """
    if isinstance(tree, str):
        return (tree,)
    return leaves(tree[0]) + leaves(tree[1])


def of_kind(kind: MeaningKind, roles: Mapping[str, str]) -> Shape:
    """Give the shape of a table that has a meaning of a kind.

    Parameters
    ----------
    kind : MeaningKind
        The kind, from core.
    roles : Mapping[str, str]
        Which column plays which role, for example
        ``{"sample": "sample", "transcript": "tx_id", "value": "tpm"}``.

    Returns
    -------
    Shape
        The key roles' columns as a list shape, the value roles' columns as
        a list shape, and the columns whose role draws from an ID system.
    """
    return Shape(
        key=list_shape([roles[r.name] for r in kind.key_roles]),
        value=list_shape([roles[r] for r in kind.value_roles]),
        ids=frozenset(roles[r.name] for r in kind.key_roles if r.draws_from is not None),
    )


def left_join(
    left: Shape, right: Shape, left_on: Sequence[str], right_on: Sequence[str]
) -> Shape:
    """Give the shape of a left join that uses the right table as a lookup.

    Parameters
    ----------
    left, right : Shape
        The two tables' shapes.
    left_on, right_on : sequence of str
        The join columns on each side, for example ``["tx_id"]`` and
        ``["transcript_id"]``.

    Returns
    -------
    Shape
        The left table's key; the pair of the two value shapes. The columns
        in ``right_on`` are gone.

    Raises
    ------
    UncoveredOperationError
        If ``right_on`` is not the right table's whole key, if a column of
        ``left_on`` is not a key column of the left table, or if a value
        column of the right table has the name of a column of the left one.

    Examples
    --------
    >>> quant = Shape(("sample", "tx_id"), "tpm", frozenset({"tx_id"}))
    >>> tx2gene = Shape("transcript_id", "gene_id", frozenset({"transcript_id"}))
    >>> left_join(quant, tx2gene, ["tx_id"], ["transcript_id"]).value
    ('tpm', 'gene_id')
    """
    if len(left_on) != len(right_on) or list_shape(list(right_on)) != right.key:
        raise UncoveredOperationError(
            f"a join must look up the right table by its whole key {leaves(right.key)}")
    outside = [c for c in left_on if c not in leaves(left.key)]
    if outside:
        raise UncoveredOperationError(f"join columns {outside} are not key columns on the left")
    clash = set(leaves(right.value)) & set(leaves(left.key) + leaves(left.value))
    if clash:
        raise UncoveredOperationError(f"columns {sorted(clash)} are in both tables")
    return Shape(
        left.key, (left.value, right.value), left.ids | (right.ids & set(leaves(right.value))))


def group_by(shape: Shape, by: Sequence[str], column: str, output: str) -> Shape:
    """Give the shape of a table grouped and aggregated over one column.

    Parameters
    ----------
    shape : Shape
        The table's shape.
    by : sequence of str
        The grouping columns, in the order written, for example
        ``["sample", "gene_id"]``. They may be key or value columns.
    column : str
        The aggregated column, for example ``"tpm"``.
    output : str
        The name of the result column.

    Returns
    -------
    Shape
        Key: ``by`` as a list shape. Value: ``output``.

    Raises
    ------
    UncoveredOperationError
        If ``column`` is not a value column, or a grouping column is not a
        column of the table.

    Examples
    --------
    >>> joined = Shape(("sample", "tx_id"), ("tpm", "gene_id"))
    >>> group_by(joined, ["sample", "gene_id"], "tpm", "tpm").key
    ('sample', 'gene_id')
    """
    if column not in leaves(shape.value):
        raise UncoveredOperationError(f"{column} is not a value column")
    unknown = [c for c in by if c not in leaves(shape.key) + leaves(shape.value)]
    if unknown or not by:
        raise UncoveredOperationError(f"cannot group by {list(by)}")
    return Shape(list_shape(list(by)), output, shape.ids & set(by))


def projection(tree: Tree, column: str, variable: str) -> str | None:
    """Write the Lean projection that picks a column out of a shape.

    Parameters
    ----------
    tree : Tree
        A key or value shape.
    column : str
        The column to pick.
    variable : str
        The Lean variable standing for a value of the shape, ``"k"`` or
        ``"v"``.

    Returns
    -------
    str or None
        The walk from the root to the column, ``.1`` for left and ``.2`` for
        right; the bare variable when the column is the whole shape;
        ``None`` when the column is not in the shape.

    Examples
    --------
    >>> projection(("sample", "tx_id"), "tx_id", "k")
    'k.2'
    >>> projection("tpm", "tpm", "v")
    'v'
    >>> projection(("a", ("b", "c")), "c", "k")
    'k.2.2'
    >>> projection("tpm", "gene_id", "v") is None
    True
    """
    if isinstance(tree, str):
        return variable if tree == column else None
    return projection(tree[0], column, variable + ".1") or projection(
        tree[1], column, variable + ".2")


def _tuple(parts: Sequence[str]) -> str:
    return parts[0] if len(parts) == 1 else "(" + ", ".join(parts) + ")"


def join_key(left: Shape, left_on: Sequence[str]) -> str:
    """Write the Lean ``key`` function of a left join.

    Parameters
    ----------
    left : Shape
        The left table's shape.
    left_on : sequence of str
        The left join columns, all key columns, for example ``["tx_id"]``.

    Returns
    -------
    str
        A ``fun`` over the left key giving the lookup key.

    Raises
    ------
    UncoveredOperationError
        If a join column is not a key column.

    Examples
    --------
    >>> join_key(Shape(("sample", "tx_id"), "tpm"), ["tx_id"])
    'fun k => k.2'
    >>> join_key(Shape(("a", ("b", "c")), "x"), ["c", "a"])
    'fun k => (k.2.2, k.1)'
    """
    parts = [projection(left.key, c, "k") for c in left_on]
    if any(part is None for part in parts):
        raise UncoveredOperationError(f"join columns {list(left_on)} are not all key columns")
    return "fun k => " + _tuple([part for part in parts if part is not None])


def group_key(shape: Shape, by: Sequence[str]) -> str:
    """Write the Lean ``key`` function of a group-by.

    Parameters
    ----------
    shape : Shape
        The table's shape.
    by : sequence of str
        The grouping columns, from the key or the value, for example
        ``["sample", "gene_id"]``.

    Returns
    -------
    str
        A ``fun`` over a row's key and value giving the group's key.

    Raises
    ------
    UncoveredOperationError
        If a grouping column is not a column of the table.

    Examples
    --------
    >>> group_key(Shape(("sample", "tx_id"), ("tpm", "gene_id")), ["sample", "gene_id"])
    'fun k v => (k.1, v.2)'
    """
    parts = [projection(shape.key, c, "k") or projection(shape.value, c, "v") for c in by]
    if any(part is None for part in parts):
        raise UncoveredOperationError(f"cannot group by {list(by)}")
    return "fun k v => " + _tuple([part for part in parts if part is not None])


def value_of(shape: Shape, column: str) -> str:
    """Write the Lean ``val`` function that picks the aggregated column.

    Parameters
    ----------
    shape : Shape
        The table's shape.
    column : str
        A value column, for example ``"tpm"``.

    Returns
    -------
    str
        A ``fun`` over a row's value.

    Raises
    ------
    UncoveredOperationError
        If the column is not a value column.

    Examples
    --------
    >>> value_of(Shape(("sample", "tx_id"), ("tpm", "gene_id")), "tpm")
    'fun v => v.1'
    """
    part = projection(shape.value, column, "v")
    if part is None:
        raise UncoveredOperationError(f"{column} is not a value column")
    return "fun v => " + part


def value_map(shape: Shape, column: str, template: str) -> str:
    """Write the Lean function that rewrites one value column and keeps the rest.

    Parameters
    ----------
    shape : Shape
        The table's shape.
    column : str
        A value column, for example ``"tpm"``.
    template : str
        The new value in Lean, with ``{x}`` where the old value goes, for
        example ``"Real.log (1 + ({x} : ℝ))"``.

    Returns
    -------
    str
        A ``fun`` over a row's value giving the new value, built back into
        the same nesting.

    Raises
    ------
    UncoveredOperationError
        If the column is not a value column.

    Examples
    --------
    >>> value_map(Shape(("sample", "tx_id"), "tpm"), "tpm", "f {x}")
    'fun v => f v'
    >>> value_map(Shape(("sample", "tx_id"), ("tpm", "gene_id")), "tpm", "f {x}")
    'fun v => (f v.1, v.2)'
    """
    if column not in leaves(shape.value):
        raise UncoveredOperationError(f"{column} is not a value column")

    def rebuilt(tree: Tree, at: str) -> str:
        if isinstance(tree, str):
            return template.replace("{x}", at) if tree == column else at
        if column not in leaves(tree):
            return at
        return f"({rebuilt(tree[0], at + '.1')}, {rebuilt(tree[1], at + '.2')})"

    return "fun v => " + rebuilt(shape.value, "v")
