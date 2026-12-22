"""Epiform: a formal layer over scientific data analysis (pre-prototype).

A notebook imports this module as ``ef``::

    import epiform as ef

    run = ef.start(study="tx2gene-demo", core="v1", name="a1-good")
    quant = run.load_parquet("data/quant.parquet", meaning=ef.DfMeaning(...))
    ...
    run.finish()
"""

from epiform._version import __version__
from epiform.engine.errors import (
    DuplicateKeyError,
    IncompleteTableError,
    MeaningError,
    RunFinishedError,
    TableCheckError,
    TrustedFileError,
    UncoveredLoadError,
    UncoveredOperationError,
    UndeclaredIdOperationError,
    UnidentifiedFileError,
    UnknownIdError,
    UnversionedIdError,
)
from epiform.kinds.frame.facade import Frame
from epiform.kinds.frame.meaning import DfMeaning
from epiform.run import Run, start

__all__ = [
    "DfMeaning",
    "DuplicateKeyError",
    "Frame",
    "IncompleteTableError",
    "MeaningError",
    "RunFinishedError",
    "Run",
    "TableCheckError",
    "TrustedFileError",
    "UncoveredLoadError",
    "UncoveredOperationError",
    "UndeclaredIdOperationError",
    "UnidentifiedFileError",
    "UnknownIdError",
    "UnversionedIdError",
    "__version__",
    "start",
]
