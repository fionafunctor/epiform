"""Epiform: a formal layer over scientific data analysis (pre-prototype).

A notebook imports this module as ``ef``::

    import epiform as ef

    run = ef.start(study="tx2gene-demo", core="v1", name="a1-good")
    quant = ef.load_parquet("data/quant.parquet", meaning=ef.DfMeaning(...))
    ...
    run.finish()
"""

from dataclasses import dataclass
from pathlib import Path

from epiform._version import __version__
from epiform.engine import session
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


@dataclass(frozen=True)
class Run:
    """A handle on a run, returned by `start`.

    Attributes
    ----------
    study : str
        The study's identifier.
    name : str
        The run's name: the one given, or the one drawn.
    """

    study: str
    name: str


def start(study: str, core: str, name: str | None = None) -> Run:
    """Start a recorded run in the current folder, which is the study folder.

    Parameters
    ----------
    study : str
        The study's identifier, for example ``"tx2gene-demo"``.
    core : str
        The core release to pin, for example ``"v1"``.
    name : str, optional
        A name for the run, for example ``"a1-good"``. Left out, a name such
        as ``"flying-zebra"`` is drawn.

    Returns
    -------
    Run
        A handle on the run.

    Raises
    ------
    FileExistsError
        If ``name`` was given and already has a record in the study.
    """
    started = session.begin(study, core, name, Path.cwd())
    return Run(started.run.study, started.run.name)
