"""The run in progress.

A `Session` is an immutable value: a run, the core release it is pinned to,
and the ledger so far. The functions here are pure: recording gives a new
session. The one mutable thing is `epiform.engine.recorder.Recorder`, which
holds the session of a run in progress; nothing is kept at module level.
"""

import re
import secrets
from dataclasses import dataclass, replace
from datetime import UTC, datetime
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
        The study folder: where ``data/`` and ``runs/`` are.
    ledger : Ledger
        What the run has recorded so far.
    started : str
        When the run started, as a UTC timestamp fit for a file name, for
        example ``"20261222T065526123456Z"``. It names the run's unfinished
        record and appears nowhere inside a record.
    """

    run: nodes.Run
    core: Core
    study_dir: Path
    ledger: Ledger
    started: str


def run_folder(study_dir: Path, name: str) -> Path:
    """Say where everything a run produces is kept.

    Parameters
    ----------
    study_dir : Path
        The study folder.
    name : str
        The run's name, for example ``"a1-good"``.

    Returns
    -------
    Path
        ``<study_dir>/runs/<name>``. The folder holds the run's record, its
        generated Lean file, Lean's output and the certificate, and a copy of
        each file written by a person or a model that a stage used: the
        script and the proof file. Those files have their own homes outside
        the run folder (for example ``scripts/`` and ``proofs/``).
    """
    return study_dir / "runs" / name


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
        ``<study_dir>/runs/<name>/record.jsonld``.
    """
    return run_folder(study_dir, name) / "record.jsonld"


def unfinished_path(study_dir: Path, name: str, started: str) -> Path:
    """Where a run's record is while the run has not finished.

    Parameters
    ----------
    study_dir : Path
        The study folder.
    name : str
        The run's name, for example ``"a1-good"``.
    started : str
        When the run started, for example ``"20261222T065526123456Z"``.

    Returns
    -------
    Path
        ``<study_dir>/runs/<name>/record.<started>.jsonld.unfinished``. The file
        is renamed to `record_path` when the run finishes. A run that stops
        early leaves it behind; it is kept until someone deletes it, and the
        timestamp keeps a later run of the same name from replacing it.
    """
    return run_folder(study_dir, name) / f"record.{started}.jsonld.unfinished"


def unfinished_records(study_dir: Path, name: str) -> tuple[Path, ...]:
    """List the records left by runs of a name that did not finish.

    Parameters
    ----------
    study_dir : Path
        The study folder.
    name : str
        The run's name.

    Returns
    -------
    tuple of Path
        The files, oldest first.
    """
    pattern = re.compile(r"record\.\d{8}T\d{12}Z\.jsonld\.unfinished")
    folder = run_folder(study_dir, name)
    if not folder.is_dir():
        return ()
    return tuple(sorted(p for p in folder.iterdir() if pattern.fullmatch(p.name)))


def begin(study: str, core: str, name: str | None, study_dir: Path, started: str) -> Session:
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
    started : str
        When the run starts, as a UTC timestamp fit for a file name, for
        example ``"20261222T065526123456Z"`` (see `timestamp`).

    Returns
    -------
    Session
        The new session, with an empty ledger.

    Raises
    ------
    FileExistsError
        If ``name`` was given and already has a finished record in the
        study: a finished record is never overwritten. Unfinished records
        of the name do not stop a new run; they stay where they are.
    """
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
    return Session(run, read_core(core), study_dir, Ledger(), started)


def _draw_name(study_dir: Path) -> str:
    while True:
        name = f"{secrets.choice(ADJECTIVES)}-{secrets.choice(NOUNS)}"
        if not record_path(study_dir, name).exists() and not unfinished_records(study_dir, name):
            return name


def timestamp(moment: datetime) -> str:
    """Write a moment as a timestamp fit for a file name.

    Parameters
    ----------
    moment : datetime
        A moment with a time zone.

    Returns
    -------
    str
        The moment in UTC to the microsecond, digits only.

    Examples
    --------
    >>> from datetime import UTC, datetime
    >>> timestamp(datetime(2026, 12, 22, 6, 55, 26, 123456, tzinfo=UTC))
    '20261222T065526123456Z'
    """
    return moment.astimezone(UTC).strftime("%Y%m%dT%H%M%S%fZ")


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
