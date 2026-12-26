"""From Polars' own expressions to Epiform's reduced form.

The reduced form is the small vocabulary the generator reads. Polars'
serialized expression tree is kept beside it in the record, unreduced, but
only the reduced form is hashed and translated. The tree's format belongs to
one Polars version; this module is known to work on 2.2.0.
"""

import json
from dataclasses import dataclass

import polars as pl

from epiform.engine.errors import UncoveredOperationError
from epiform.engine.ids import Json

FUNCTIONS = {"Sum": "sum", "Mean": "mean"}
REWRITES = {"Log1p": "log1p"}


@dataclass(frozen=True)
class Aggregation:
    """One aggregation of a group-by, reduced.

    Attributes
    ----------
    output : str
        The result column, for example ``"tpm"``.
    function : str
        ``"sum"`` or ``"mean"``.
    column : str
        The aggregated column, for example ``"tpm"``.
    tree : Json
        Polars' serialized expression, for example
        ``{"Agg": {"Sum": {"Column": "tpm"}}}``.
    """

    output: str
    function: str
    column: str
    tree: Json


def tree_of(expr: pl.Expr) -> Json:
    """Give Polars' serialized tree of an expression.

    Parameters
    ----------
    expr : pl.Expr
        Any expression.

    Returns
    -------
    Json
        The tree, for example ``{"Column": "tpm"}`` for ``pl.col("tpm")``.
    """
    tree: Json = json.loads(expr.meta.serialize(format="json"))
    return tree


def aggregation(expr: pl.Expr) -> Aggregation:
    """Reduce an aggregation expression.

    Parameters
    ----------
    expr : pl.Expr
        The sum or the mean of one column, with or without an alias, for
        example ``pl.col("tpm").sum()``.

    Returns
    -------
    Aggregation
        The reduced form.

    Raises
    ------
    UncoveredOperationError
        If the expression is anything else.

    Examples
    --------
    >>> import polars as pl
    >>> reduced = aggregation(pl.col("tpm").sum().alias("gene_tpm"))
    >>> (reduced.output, reduced.function, reduced.column)
    ('gene_tpm', 'sum', 'tpm')
    """
    tree = tree_of(expr)
    inner, alias = tree, None
    if isinstance(inner, dict) and list(inner) == ["Alias"]:
        pair = inner["Alias"]
        if isinstance(pair, list) and len(pair) == 2 and isinstance(pair[1], str):
            inner, alias = pair[0], pair[1]
    if isinstance(inner, dict) and list(inner) == ["Agg"]:
        agg = inner["Agg"]
        if isinstance(agg, dict) and len(agg) == 1:
            (name, argument), = agg.items()
            if name in FUNCTIONS and isinstance(argument, dict) and list(argument) == ["Column"]:
                column = argument["Column"]
                if isinstance(column, str):
                    return Aggregation(alias or column, FUNCTIONS[name], column, tree)
    raise UncoveredOperationError(
        "only the sum or the mean of one column is covered as an aggregation")


@dataclass(frozen=True)
class Rewrite:
    """One column rewritten by a function of its own values, reduced.

    Attributes
    ----------
    output : str
        The column written, for example ``"tpm"``. Always ``column``: the
        rewrite is in place.
    function : str
        ``"log1p"``, the natural logarithm of one plus the value.
    column : str
        The column read, for example ``"tpm"``.
    tree : Json
        Polars' serialized expression, for example
        ``{"Function": {"input": [{"Column": "tpm"}], "function": "Log1p"}}``.
    """

    output: str
    function: str
    column: str
    tree: Json


def rewrite(expr: pl.Expr) -> Rewrite:
    """Reduce an expression that rewrites one column in place.

    Parameters
    ----------
    expr : pl.Expr
        ``pl.col(c).log1p()``, with no alias or with ``c`` itself as the
        alias.

    Returns
    -------
    Rewrite
        The reduced form.

    Raises
    ------
    UncoveredOperationError
        If the expression is anything else, for example ``pl.col(c) * 2``,
        ``(pl.col(c) + 1).log()`` or a ``log1p`` written to a new column.

    Examples
    --------
    >>> import polars as pl
    >>> reduced = rewrite(pl.col("tpm").log1p())
    >>> (reduced.output, reduced.function, reduced.column)
    ('tpm', 'log1p', 'tpm')
    """
    tree = tree_of(expr)
    inner, alias = tree, None
    if isinstance(inner, dict) and list(inner) == ["Alias"]:
        pair = inner["Alias"]
        if isinstance(pair, list) and len(pair) == 2 and isinstance(pair[1], str):
            inner, alias = pair[0], pair[1]
    if isinstance(inner, dict) and list(inner) == ["Function"]:
        call = inner["Function"]
        if isinstance(call, dict) and set(call) == {"input", "function"}:
            name, arguments = call["function"], call["input"]
            if (isinstance(name, str) and name in REWRITES and isinstance(arguments, list)
                    and len(arguments) == 1):
                argument = arguments[0]
                if isinstance(argument, dict) and list(argument) == ["Column"]:
                    column = argument["Column"]
                    if isinstance(column, str) and alias in (None, column):
                        return Rewrite(column, REWRITES[name], column, tree)
    raise UncoveredOperationError(
        "only log1p of one column, written back to that column, is covered in with_columns")


def rewritten_columns(expr: pl.Expr) -> tuple[str, ...]:
    """Name the columns an expression reads and does more than pass through.

    Parameters
    ----------
    expr : pl.Expr
        Any expression.

    Returns
    -------
    tuple of str
        Empty for a bare column reference, with or without an alias.
        Otherwise every column the expression reads, for example
        ``("tx_id",)`` for ``pl.col("tx_id").str.replace(...)``.

    Examples
    --------
    >>> import polars as pl
    >>> rewritten_columns(pl.col("tx_id").alias("transcript"))
    ()
    >>> rewritten_columns(pl.col("tx_id").str.to_uppercase())
    ('tx_id',)
    """
    if expr.meta.undo_aliases().meta.is_column():
        return ()
    return tuple(expr.meta.root_names())
