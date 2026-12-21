"""Loading files into wrapped frames.

A loader reads a file, works out what the loaded table means, checks what
can be checked on the data, and gives back the rows with the nodes that
record the load. It records nothing itself: the run object does that.
"""

import hashlib
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import polars as pl

from epiform.engine import ids, nodes
from epiform.engine.session import Session
from epiform.engine.errors import (
    DuplicateKeyError,
    IncompleteTableError,
    MeaningError,
    TrustedFileError,
    UncoveredLoadError,
    UnidentifiedFileError,
    UnknownIdError,
    UnversionedIdError,
)
from epiform.kb import core as kb_core
from epiform.kb import sources
from epiform.kinds.frame import checks
from epiform.kinds.frame.meaning import DfMeaning


@dataclass(frozen=True)
class Loaded:
    """What a loader gives back.

    Attributes
    ----------
    data : pl.DataFrame
        The rows.
    table : nodes.Table
        The table's node.
    record : tuple of nodes.Node
        Every node that records the load, in record order: the file, the
        operation, the table, its meaning, then the checks that passed.
    """

    data: pl.DataFrame
    table: nodes.Table
    record: tuple[nodes.Node, ...]


def _file_node(path: Path) -> nodes.File:
    data = path.read_bytes()
    return nodes.File(path.name, hashlib.sha256(data).hexdigest(), len(data))


def _columns(frame: pl.DataFrame) -> tuple[nodes.Column, ...]:
    return tuple(nodes.Column(name, str(dtype)) for name, dtype in frame.schema.items())


@lru_cache(maxsize=4)
def _gtf_rows(
    path: Path, sha256: str, features: tuple[str, ...], attributes: tuple[str, ...]
) -> tuple[tuple[str, ...], ...]:
    # ``sha256`` is part of the cache key: a changed file is read again.
    return tuple(sources.feature_attributes(path, features, attributes))


def read_id_set(core: kb_core.Core, id_set: kb_core.IdSet, study_dir: Path) -> frozenset[str]:
    """Read the IDs of an ID set from the trusted file its recipe names.

    Parameters
    ----------
    core : kb_core.Core
        The core release.
    id_set : kb_core.IdSet
        The ID set's entry in core.
    study_dir : Path
        The study folder. The trusted file is looked for in its ``data``
        folder, under its published name.

    Returns
    -------
    frozenset of str
        The IDs.

    Raises
    ------
    TrustedFileError
        If the file is absent, does not have the checksum core records, or
        yields IDs that differ from the ones seen at onboarding.
    """
    dataset = next(d for d in core.datasets if d.iri == id_set.taken_from)
    path = study_dir / "data" / dataset.file_name
    if not path.exists():
        raise TrustedFileError(
            f"{dataset.file_name} is needed in {path.parent} to check IDs; "
            f"it is published at {dataset.download_url}")
    sha256 = hashlib.sha256(path.read_bytes()).hexdigest()
    if sha256 != dataset.sha256:
        raise TrustedFileError(f"{path} does not have the checksum core records")
    rows = _gtf_rows(path, sha256, (id_set.feature,), (id_set.column,))
    found = frozenset(row[0] for row in rows)
    if (len(found), sources.fingerprint(found)) != (id_set.size, id_set.fingerprint):
        raise TrustedFileError(f"the IDs read from {path} are not the ones core recorded")
    return found


def load_gtf(
    current: Session,
    path: str | Path,
    features: list[str] | None = None,
    keep_cols: list[str] | None = None,
) -> Loaded:
    """Load rows of a GENCODE annotation file.

    The file is identified by its checksum. Its release, and what the loaded
    table means, come from core and not from the file's name.

    Parameters
    ----------
    current : Session
        The run the load belongs to.
    path : str or Path
        A gzip-compressed GTF file, for example
        ``"data/gencode.v38.annotation.gtf.gz"``.
    features : list of str, optional
        The feature kinds to keep. Only ``["transcript"]`` is covered.
    keep_cols : list of str, optional
        The attributes to keep as columns, in order. Only
        ``["transcript_id", "gene_id"]`` is covered.

    Returns
    -------
    Loaded
        One row per kept GTF row, with ``keep_cols`` as its columns.

    Raises
    ------
    UnidentifiedFileError
        If the file's checksum matches no dataset core trusts.
    UncoveredLoadError
        If core gives no meaning for this combination of arguments.
    """
    file = _file_node(Path(path))
    dataset = kb_core.dataset_by_sha256(current.core, file.sha256)
    if dataset is None:
        raise UnidentifiedFileError(file.file_name)
    params = ids.canonical({"features": features, "keep_cols": keep_cols})
    entry = kb_core.loaded_table(current.core, dataset.iri, "load_gtf", params)
    if entry is None or features is None or keep_cols is None:
        raise UncoveredLoadError(f"load_gtf with {params} has no meaning in core")

    rows = _gtf_rows(Path(path), file.sha256, tuple(features), tuple(keep_cols))
    data = pl.DataFrame(
        {c: [row[i] for row in rows] for i, c in enumerate(keep_cols)},
        schema={c: pl.String for c in keep_cols},
    )

    file = nodes.File(file.file_name, file.sha256, file.size_bytes,
                      identified_as=dataset.iri, identification_tier="exact-checksum")
    meaning = nodes.Meaning(entry.kind, dataset.release, entry.roles, entry.complete)
    operation = nodes.Operation(
        current.run.iri, "load_gtf", params, (("file", file.iri),), meaning.iri)
    table = nodes.Table(operation.hash, _columns(data), meaning.iri, "knowledge-base")
    return Loaded(data, table, (file, operation, table, meaning))


def load_parquet(current: Session, path: str | Path, meaning: DfMeaning) -> Loaded:
    """Load a parquet file and attach a declared meaning to it.

    The meaning is checked against the data here, in this order, and the
    first failure is raised: versioned IDs carry a version; IDs belong to
    the set core names for the kind and release; no key appears twice; and,
    when ``complete`` is claimed, no key combination is missing.

    Parameters
    ----------
    current : Session
        The run the load belongs to.
    path : str or Path
        A parquet file, for example ``"data/quant.parquet"``.
    meaning : DfMeaning
        What the table means: its kind, release, roles and completeness.

    Returns
    -------
    Loaded
        The table, with its meaning and the checks that passed.

    Raises
    ------
    MeaningError
        If core has no such kind, the roles are not the kind's roles, or
        core has no ID set for the release.
    UnversionedIdError, UnknownIdError, DuplicateKeyError, IncompleteTableError
        If a check fails; each carries the columns and a count.
    epiform.engine.errors.TrustedFileError
        If a trusted file needed to read an ID set is absent or changed.
    """
    core = current.core
    file = _file_node(Path(path))
    data = pl.read_parquet(path)

    kind = kb_core.kind(core, meaning.kind)
    if kind is None:
        raise MeaningError(f"core has no meaning kind {meaning.kind}")
    expected = {r.name for r in kind.key_roles} | set(kind.value_roles)
    if set(meaning.roles) != expected:
        raise MeaningError(
            f"{meaning.kind} has roles {sorted(expected)}, not {sorted(meaning.roles)}")

    meaning_node = meaning.node()
    operation = nodes.Operation(
        current.run.iri, "load_parquet", ids.EMPTY_OBJECT, (("file", file.iri),),
        meaning_node.iri)
    keys = tuple(meaning.roles[r.name] for r in kind.key_roles)
    passed: list[nodes.Check] = []

    def passed_check(spec_property: str, name: str, params: ids.Json) -> None:
        passed.append(nodes.Check(
            operation.iri, spec_property, name, "pass", 0, ids.canonical(params)))

    enumerated: list[tuple[str, kb_core.IdSet]] = []
    for role in kind.key_roles:
        if role.draws_from is None:
            continue
        column = meaning.roles[role.name]
        system = kb_core.id_system(core, role.draws_from)
        id_set = kb_core.id_set(core, role.draws_from, meaning.release)
        if system is None or id_set is None:
            raise MeaningError(
                f"core has no ID set for {role.name} in release {meaning.release}")
        if system.ids_carry_version:
            count = checks.unversioned_ids(data, column)
            if count:
                raise UnversionedIdError((column,), count)
            passed_check("P8", "ids-carry-version", {"column": column})
        enumerated.append((column, id_set))

    for column, id_set in enumerated:
        count = checks.unknown_ids(data, column, read_id_set(core, id_set, current.study_dir))
        if count:
            raise UnknownIdError((column,), count)
        passed_check("P3", "ids-in-declared-set", {"column": column, "set": id_set.iri})

    count = checks.repeated_keys(data, keys)
    if count:
        raise DuplicateKeyError(keys, count)
    passed_check("P20", "key-rows-unique", {"columns": list(keys)})

    if meaning.complete:
        sizes = dict((column, id_set.size) for column, id_set in enumerated)
        count = checks.missing_rows(data, keys, tuple(sizes.get(k) for k in keys))
        if count:
            raise IncompleteTableError(keys, count)
        passed_check("P20", "rows-complete", {"columns": list(keys)})

    table = nodes.Table(operation.hash, _columns(data), meaning_node.iri, "user-declared")
    return Loaded(data, table, (file, operation, table, meaning_node, *passed))
