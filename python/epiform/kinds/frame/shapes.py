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
