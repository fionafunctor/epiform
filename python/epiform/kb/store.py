"""The study's graph store: finished run records, loaded and accepted.

The store is a pyoxigraph database in the study directory, at
``.epiform/store``. It holds one named graph per core release, one per
integrated run (the graph's name is the run's identifier) and one for the
study, which says which runs were accepted and the checksum of each record
file.

The record files in ``staging/`` and the core release files stay the source:
the store can be deleted and built again from them. Nothing on the path from
a record to its Lean file reads the store (prototype; see
``docs/postponed.md``).
"""

import hashlib
from dataclasses import dataclass
from importlib import resources
from pathlib import Path

import pyoxigraph as pox

from epiform.engine import session
from epiform.engine.record import from_jsonld

EF = "urn:epiform:vocab:"
ACCEPTED_RUN = pox.NamedNode(EF + "acceptedRun")
RECORD_SHA256 = pox.NamedNode(EF + "recordSha256")


class IntegrationError(Exception):
    """A run cannot be integrated. The message says why."""


@dataclass(frozen=True)
class Integrated:
    """What integrating a run did.

    Attributes
    ----------
    run : str
        The run's identifier, also the name of its graph, for example
        ``"urn:epiform:run:tx2gene-demo:a1-good"``.
    study : str
        The study graph's name, for example
        ``"urn:epiform:study:tx2gene-demo"``.
    record_sha256 : str
        SHA-256 of the record file, 64 hex digits.
    statements : int
        How many statements the run's graph holds.
    already_there : bool
        Whether the same record had been integrated before; nothing changed.
    """

    run: str
    study: str
    record_sha256: str
    statements: int
    already_there: bool


def store_path(study_dir: Path) -> Path:
    """Say where a study's store is kept.

    Parameters
    ----------
    study_dir : Path
        The study directory, for example ``examples/tx2gene``.

    Returns
    -------
    Path
        ``<study_dir>/.epiform/store``. The folder is local to a machine and
        kept out of git.
    """
    return study_dir / ".epiform" / "store"


def study_iri(study: str) -> str:
    """Name a study's graph.

    Parameters
    ----------
    study : str
        The study's identifier, for example ``"tx2gene-demo"``.

    Returns
    -------
    str
        For example ``"urn:epiform:study:tx2gene-demo"``.
    """
    return f"urn:epiform:study:{study}"


def integrate(study_dir: Path, name: str) -> Integrated:
    """Load a finished run record into the study's store and accept it.

    The record is read back first, which recomputes every identifier in it.
    Its statements go into a graph named by the run; core's release goes in
    if it is not there yet; the study graph gains "this run is accepted" and
    the record file's checksum. All of it is one transaction.

    Parameters
    ----------
    study_dir : Path
        The study directory.
    name : str
        The run's name, for example ``"a1-good"``.

    Returns
    -------
    Integrated
        What was done. Integrating the same record again changes nothing.

    Raises
    ------
    IntegrationError
        If the run has no finished record (an unfinished record is never
        integrated), if the record names another run or is not marked
        finished, or if a different record was already integrated under
        this run's identifier.
    epiform.engine.record.RecordError
        If the file is not a record, or was altered.
    """
    path = session.record_path(study_dir, name)
    if not path.exists():
        unfinished = len(session.unfinished_records(study_dir, name))
        raise IntegrationError(
            f"run {name!r} has no finished record"
            + (f" ({unfinished} unfinished); only a finished run is integrated" if unfinished else ""))
    raw = path.read_bytes()
    text = raw.decode("utf-8")
    record = from_jsonld(text)
    if record.run.status != "finished" or record.run.name != name:
        raise IntegrationError(f"{path.name} is not the finished record of run {name!r}")
    sha = hashlib.sha256(raw).hexdigest()
    run, study = pox.NamedNode(record.run.iri), pox.NamedNode(study_iri(record.run.study))

    store_path(study_dir).parent.mkdir(parents=True, exist_ok=True)
    store = pox.Store(str(store_path(study_dir)))
    known = [q.object.value for q in store.quads_for_pattern(run, RECORD_SHA256, None, study)
             if isinstance(q.object, pox.Literal)]
    if known and known != [sha]:
        raise IntegrationError(
            f"{record.run.iri} is already integrated from a different record file")
    if not known:
        core_graph = pox.NamedNode(record.run.core)
        release = record.run.core.rsplit(":", 1)[-1]
        new = list(pox.parse(text, format=pox.RdfFormat.JSON_LD))
        if not store.contains_named_graph(core_graph):
            core_text = resources.files("epiform.kb").joinpath(
                "releases", f"{release}.nq").read_text(encoding="utf-8")
            new.extend(pox.parse(core_text, format=pox.RdfFormat.N_QUADS))
        new.append(pox.Quad(study, ACCEPTED_RUN, run, study))
        new.append(pox.Quad(run, RECORD_SHA256, pox.Literal(sha), study))
        store.extend(new)
        store.flush()
    count = sum(1 for _ in store.quads_for_pattern(None, None, None, run))
    return Integrated(record.run.iri, study.value, sha, count, bool(known))


def accepted_runs(study_dir: Path, study: str) -> tuple[tuple[str, str], ...]:
    """List the runs a study's store has accepted.

    Parameters
    ----------
    study_dir : Path
        The study directory.
    study : str
        The study's identifier, for example ``"tx2gene-demo"``.

    Returns
    -------
    tuple of (str, str)
        Each run's identifier with the checksum of its record file, sorted.
        Empty when the study has no store yet.
    """
    if not store_path(study_dir).exists():
        return ()
    store = pox.Store.read_only(str(store_path(study_dir)))
    graph = pox.NamedNode(study_iri(study))
    return tuple(sorted(
        (q.subject.value, q.object.value)
        for q in store.quads_for_pattern(None, RECORD_SHA256, None, graph)
        if isinstance(q.subject, pox.NamedNode) and isinstance(q.object, pox.Literal)))
