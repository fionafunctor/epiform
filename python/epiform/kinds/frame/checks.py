"""Checks made on a table when a meaning is attached to it.

Pure functions from a data frame to a count of offending values. Zero means
the check passes. They look at the data; Lean never does.
"""

import polars as pl

from epiform.kb.sources import VERSIONED_PATTERN


def unversioned_ids(frame: pl.DataFrame, column: str) -> int:
    """Count the distinct IDs in a column that carry no version (spec P8).

    Parameters
    ----------
    frame : pl.DataFrame
        The table.
    column : str
        An ID column, for example ``"tx_id"``.

    Returns
    -------
    int
        The number of distinct values without a version.

    Examples
    --------
    >>> import polars as pl
    >>> unversioned_ids(pl.DataFrame({"tx_id": ["ENST1.2", "ENST2", "ENST2"]}), "tx_id")
    1
    """
    distinct = frame.get_column(column).unique()
    return int((~distinct.str.contains(VERSIONED_PATTERN)).sum())


def unknown_ids(frame: pl.DataFrame, column: str, known: frozenset[str]) -> int:
    """Count the distinct IDs in a column that are not in a set (spec P3).

    Parameters
    ----------
    frame : pl.DataFrame
        The table.
    column : str
        An ID column.
    known : frozenset of str
        The IDs of the set the column is declared to draw from.

    Returns
    -------
    int
        The number of distinct values outside the set.

    Examples
    --------
    >>> import polars as pl
    >>> unknown_ids(pl.DataFrame({"t": ["a", "b", "b", "c"]}), "t", frozenset({"a"}))
    2
    """
    distinct = frame.get_column(column).unique()
    return int((~distinct.is_in(list(known))).sum())


def repeated_keys(frame: pl.DataFrame, columns: tuple[str, ...]) -> int:
    """Count the keys that appear on more than one row (spec P20).

    Parameters
    ----------
    frame : pl.DataFrame
        The table.
    columns : tuple of str
        The key columns, for example ``("sample", "tx_id")``.

    Returns
    -------
    int
        The number of distinct keys with more than one row.

    Examples
    --------
    >>> import polars as pl
    >>> repeated_keys(pl.DataFrame({"s": ["x", "x", "y"], "t": ["a", "a", "a"]}), ("s", "t"))
    1
    """
    return int(frame.group_by(columns).len().filter(pl.col("len") > 1).height)


def missing_rows(
    frame: pl.DataFrame, columns: tuple[str, ...], set_sizes: tuple[int | None, ...]
) -> int:
    """Count the key combinations a complete table would have and this one lacks (spec P20).

    Meant to run after `unknown_ids` and `repeated_keys` have passed.

    Parameters
    ----------
    frame : pl.DataFrame
        The table.
    columns : tuple of str
        The key columns.
    set_sizes : tuple of (int or None)
        For each key column, the size of the set it draws from. ``None``
        for a set that is not enumerated; that set is taken to be the values
        that appear in the column.

    Returns
    -------
    int
        The number of missing rows: the product of the set sizes, less the
        number of distinct keys present.

    Examples
    --------
    >>> import polars as pl
    >>> table = pl.DataFrame({"s": ["x", "x", "y"], "t": ["a", "b", "a"]})
    >>> missing_rows(table, ("s", "t"), (None, 2))
    1
    """
    expected = 1
    for column, size in zip(columns, set_sizes, strict=True):
        expected *= frame.get_column(column).n_unique() if size is None else size
    return expected - frame.select(columns).unique().height


def bad_lookup_keys(right: pl.DataFrame, columns: tuple[str, ...]) -> int:
    """Count what stops a table from being a lookup on some columns (spec P2).

    Parameters
    ----------
    right : pl.DataFrame
        The lookup table of a join.
    columns : tuple of str
        Its join columns, for example ``("transcript_id",)``.

    Returns
    -------
    int
        The number of distinct keys with more than one row, plus the number
        of rows with a missing key.

    Examples
    --------
    >>> import polars as pl
    >>> bad_lookup_keys(pl.DataFrame({"t": ["a", "a", None, "b"]}), ("t",))
    2
    """
    missing = right.filter(pl.any_horizontal(pl.col(columns).is_null()))
    present = right.filter(pl.all_horizontal(pl.col(columns).is_not_null()))
    return repeated_keys(present, columns) + missing.height


def keys_not_found(
    left: pl.DataFrame, left_on: tuple[str, ...], right: pl.DataFrame, right_on: tuple[str, ...]
) -> int:
    """Count the left keys of a join that the right table lacks (spec P3).

    Parameters
    ----------
    left, right : pl.DataFrame
        The two tables.
    left_on, right_on : tuple of str
        The join columns on each side.

    Returns
    -------
    int
        The number of distinct left keys with no row on the right.

    Examples
    --------
    >>> import polars as pl
    >>> left = pl.DataFrame({"x": ["a", "a", "b", "c"]})
    >>> keys_not_found(left, ("x",), pl.DataFrame({"y": ["a"]}), ("y",))
    2
    """
    keys = left.select(left_on).unique()
    return int(keys.join(right, left_on=left_on, right_on=right_on, how="anti").height)

