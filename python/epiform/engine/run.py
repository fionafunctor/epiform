"""Starting a run from a notebook.

`start` is what a notebook calls as ``ef.start``; it returns a `Run` handle.
"""

from dataclasses import dataclass
from pathlib import Path

from epiform.engine import session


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
