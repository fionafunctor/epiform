"""The run in progress.

A `Session` is an immutable value: a run, the core release it is pinned to,
and the ledger so far. The functions here are pure: recording gives a new
session. The one mutable thing is `epiform.engine.recorder.Recorder`, which
holds the session of a run in progress; nothing is kept at module level.
"""

import secrets
from dataclasses import dataclass, replace
from pathlib import Path

import polars as pl

from epiform._version import __version__
from epiform.engine import nodes
from epiform.engine.ledger import Ledger, record
from epiform.kb.core import Core, read_core

ADJECTIVES = ("amber", "brisk", "calm", "dapper", "eager", "flying", "gentle", "humble")
NOUNS = ("badger", "curlew", "heron", "lynx", "marmot", "otter", "wren", "zebra")


@dataclass(frozen=True)
class Session:
    """A run in progress.

    Attributes
    ----------
    run : nodes.Run
        The run's own node.
    core : Core
        The pinned core release, read once when the run started.
    study_dir : Path
        The study folder: where ``data/`` and ``staging/`` are.
    ledger : Ledger
        What the run has recorded so far.
    """

    run: nodes.Run
    core: Core
    study_dir: Path
    ledger: Ledger


def record_path(study_dir: Path, name: str) -> Path:
    """Where a finished run's record is.

    Parameters
    ----------
    study_dir : Path
        The study folder.
    name : str
        The run's name, for example ``"a1-good"``.

    Returns
    -------
    Path
        ``<study_dir>/staging/<name>.jsonld``.
    """
    return study_dir / "staging" / f"{name}.jsonld"


def unfinished_path(study_dir: Path, name: str) -> Path:
    """Where a run's record is while the run has not finished.

    Parameters
    ----------
    study_dir : Path
        The study folder.
    name : str
        The run's name, for example ``"a1-good"``.

    Returns
    -------
    Path
        ``<study_dir>/staging/<name>.jsonld.unfinished``. The file is renamed
        to `record_path` when the run finishes, so a file with this name is
        the record of a run that is still going or that stopped early.
    """
    return study_dir / "staging" / f"{name}.jsonld.unfinished"


def begin(
    study: str,
    core: str,
    name: str | None,
    study_dir: Path,
    overwrite_unfinished: bool = True,
) -> Session:
    """Start a run.

    Parameters
    ----------
    study : str
        The study's identifier, for example ``"tx2gene-demo"``.
    core : str
        The core release to pin, for example ``"v1"``.
    name : str or None
        The run's name. ``None`` draws an adjective-noun name, such as
        ``"flying-zebra"``, that has no record in the study yet, finished or
        not.
    study_dir : Path
        The study folder.
    overwrite_unfinished : bool, default True
        Whether a given ``name`` may be taken when all it has is the record
        of a run that did not finish. That record is then replaced.

    Returns
    -------
    Session
        The new session, with an empty ledger.

    Raises
    ------
    FileExistsError
        If ``name`` was given and already has a finished record in the
        study: a finished record is never overwritten. Also if it has an
        unfinished record and ``overwrite_unfinished`` is false.
    epiform.kb.core.CoreError
        If the core release does not exist or is malformed.
    """
    if name is None:
        name = _draw_name(study_dir)
    elif record_path(study_dir, name).exists():
        raise FileExistsError(f"run {name} already has a record in this study")
    elif not overwrite_unfinished and unfinished_path(study_dir, name).exists():
        raise FileExistsError(f"run {name} has an unfinished record in this study")
    run = nodes.Run(
        study=study,
        name=name,
        core=f"urn:epiform:core:{core}",
        status="started",
        software=(
            nodes.Software("epiform", __version__),
            nodes.Software("polars", pl.__version__),
        ),
    )
    return Session(run, read_core(core), study_dir, Ledger())


def _draw_name(study_dir: Path) -> str:
    while True:
        name = f"{secrets.choice(ADJECTIVES)}-{secrets.choice(NOUNS)}"
        taken = (record_path(study_dir, name), unfinished_path(study_dir, name))
        if not any(path.exists() for path in taken):
            return name


def finished(session: Session) -> Session:
    """Mark a session's run as finished.

    Parameters
    ----------
    session : Session
        The session. It is not changed.

    Returns
    -------
    Session
        The same session with the run's status ``"finished"``.
    """
    return replace(session, run=replace(session.run, status="finished"))


def record_nodes(session: Session, *new: nodes.Node) -> Session:
    """Record nodes in a session.

    Parameters
    ----------
    session : Session
        The session so far. It is not changed.
    *new : nodes.Node
        The nodes, in the order they should appear.

    Returns
    -------
    Session
        The session with the nodes recorded.

    Raises
    ------
    epiform.engine.ledger.LedgerConflict
        If a node clashes with one already recorded.
    """
    ledger = session.ledger
    for node in new:
        ledger = record(ledger, node)
    return replace(session, ledger=ledger)
