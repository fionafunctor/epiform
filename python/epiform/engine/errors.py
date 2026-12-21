"""Errors Epiform raises to the notebook user."""


class TableCheckError(Exception):
    """A check made when a meaning was attached to a table failed.

    The subclasses say which check.

    Parameters
    ----------
    columns : tuple of str
        The column or columns the check looked at, for example
        ``("tx_id",)`` or ``("sample", "tx_id")``.
    count : int
        The number of offending values. For a completeness failure, the
        number of missing rows.

    Attributes
    ----------
    columns : tuple of str
    count : int
    """

    what = "fail a check"

    def __init__(self, columns: tuple[str, ...], count: int) -> None:
        super().__init__(f"{count} values of {', '.join(columns)} {self.what}")
        self.columns = columns
        self.count = count


class UnversionedIdError(TableCheckError):
    """IDs of a versioned ID system have no version (spec P8)."""

    what = "carry no version"


class UnknownIdError(TableCheckError):
    """IDs are not in the set the declared meaning names (spec P3)."""

    what = "are not in the declared ID set"


class DuplicateKeyError(TableCheckError):
    """A key appears on more than one row (spec P20)."""

    what = "appear more than once"


class IncompleteTableError(TableCheckError):
    """A table declared complete lacks rows (spec P20)."""

    what = "are missing from a table declared complete"


class UndeclaredIdOperationError(Exception):
    """An operation rewrote an ID column without being a declared mapping (spec P9).

    Parameters
    ----------
    column : str
        The ID column the operation rewrote, for example ``"tx_id"``.

    Attributes
    ----------
    column : str
    """

    def __init__(self, column: str) -> None:
        super().__init__(f"undeclared operation on ID column {column}")
        self.column = column
