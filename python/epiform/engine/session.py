"""The run in progress.

A `Session` is an immutable value: a run, the core release it is pinned to,
and the ledger so far. The module keeps one current session, which the
notebook-level calls (`epiform.start`, the loaders, the frame methods) read
and replace. That single variable is the only mutable state in the engine.
"""

import secrets
from dataclasses import dataclass, replace
from pathlib import Path

import polars as pl

from epiform._version import __version__
from epiform.engine import nodes
from epiform.engine.errors import NoActiveRunError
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


_current: Session | None = None


def record_path(study_dir: Path, name: str) -> Path:
    """Where a run's record is written.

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


def begin(study: str, core: str, name: str | None, study_dir: Path) -> Session:
    """Start a run and make it the current one.

    Parameters
    ----------
    study : str
        The study's identifier, for example ``"tx2gene-demo"``.
    core : str
        The core release to pin, for example ``"v1"``.
    name : str or None
        The run's name. ``None`` draws an adjective-noun name, such as
        ``"flying-zebra"``, that has no record in the study yet.
    study_dir : Path
        The study folder.

    Returns
    -------
    Session
        The new current session, with a ledger holding the run's node.

    Raises
    ------
    FileExistsError
        If ``name`` was given and already has a record in the study.
        Records are never overwritten.
    epiform.kb.core.CoreError
        If the core release does not exist or is malformed.
    """
    global _current
    if name is None:
        name = _draw_name(study_dir)
    elif record_path(study_dir, name).exists():
        raise FileExistsError(f"run {name} already has a record in this study")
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
    _current = Session(run, read_core(core), study_dir, Ledger())
    return _current


def _draw_name(study_dir: Path) -> str:
    while True:
        name = f"{secrets.choice(ADJECTIVES)}-{secrets.choice(NOUNS)}"
        if not record_path(study_dir, name).exists():
            return name


def current() -> Session:
    """Give the run in progress.

    Returns
    -------
    Session
        The current session.

    Raises
    ------
    NoActiveRunError
        If no run is in progress.
    """
    if _current is None:
        raise NoActiveRunError("no run in progress: call ef.start first")
    return _current


def record_nodes(*new: nodes.Node) -> Session:
    """Record nodes in the current run.

    Parameters
    ----------
    *new : nodes.Node
        The nodes, in the order they should appear.

    Returns
    -------
    Session
        The new current session.

    Raises
    ------
    NoActiveRunError
        If no run is in progress.
    epiform.engine.ledger.LedgerConflict
        If a node clashes with one already recorded.
    """
    global _current
    session = current()
    ledger = session.ledger
    for node in new:
        ledger = record(ledger, node)
    _current = replace(session, ledger=ledger)
    return _current


def end() -> Session:
    """End the current run.

    Returns
    -------
    Session
        The session as it ended, with the run's status ``"finished"``.
        No run is in progress afterwards.

    Raises
    ------
    NoActiveRunError
        If no run is in progress.
    """
    global _current
    session = current()
    _current = None
    return replace(session, run=replace(session.run, status="finished"))
