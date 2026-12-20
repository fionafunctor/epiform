"""Epiform: a formal layer over scientific data analysis (pre-prototype)."""

from epiform.engine.errors import (
    DuplicateKeyError,
    IncompleteTableError,
    TableCheckError,
    UndeclaredIdOperationError,
    UnknownIdError,
    UnversionedIdError,
)

__all__ = [
    "DuplicateKeyError",
    "IncompleteTableError",
    "TableCheckError",
    "UndeclaredIdOperationError",
    "UnknownIdError",
    "UnversionedIdError",
]

__version__ = "0.0.1"
