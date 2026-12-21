"""Epiform: a formal layer over scientific data analysis (pre-prototype).

A notebook imports this module as ``ef``::

    import epiform as ef

    run = ef.start(study="tx2gene-demo", core="v1", name="a1-good")
    quant = ef.load_parquet("data/quant.parquet", meaning=ef.DfMeaning(...))
    ...
    run.finish()
"""

from epiform._version import __version__
from epiform.engine.errors import (
    DuplicateKeyError,
    IncompleteTableError,
    MeaningError,
    NoActiveRunError,
    TableCheckError,
    TrustedFileError,
    UncoveredLoadError,
    UndeclaredIdOperationError,
    UnidentifiedFileError,
    UnknownIdError,
    UnversionedIdError,
)
from epiform.engine.run import Run, start
from epiform.kinds.frame.facade import Frame
from epiform.kinds.frame.loaders import load_gtf, load_parquet
from epiform.kinds.frame.meaning import DfMeaning

__all__ = [
    "DfMeaning",
    "DuplicateKeyError",
    "Frame",
    "IncompleteTableError",
    "MeaningError",
    "NoActiveRunError",
    "Run",
    "TableCheckError",
    "TrustedFileError",
    "UncoveredLoadError",
    "UndeclaredIdOperationError",
    "UnidentifiedFileError",
    "UnknownIdError",
    "UnversionedIdError",
    "__version__",
    "load_gtf",
    "load_parquet",
    "start",
]
