"""Core: what a core release records, read into typed values.

A core release is one named graph in one N-Quads file
(``docs/interfaces.md``, section 8). `read_core` reads the file once and
checks its shape, so a malformed entry stops a run at its start and not in
the middle.
"""

import json
from dataclasses import dataclass
from importlib import resources

import pyoxigraph as pox

from epiform.engine.ids import CanonicalJson, Json, canonical

EF = "urn:epiform:vocab:"
RDF_TYPE = "http://www.w3.org/1999/02/22-rdf-syntax-ns#type"
DCAT = "http://www.w3.org/ns/dcat#"
DCTERMS = "http://purl.org/dc/terms/"
SPDX = "http://spdx.org/rdf/terms#"


class CoreError(Exception):
    """A core release file is missing or does not have the expected shape."""


@dataclass(frozen=True)
class TrustedDataset:
    """A file core trusts, and what was established about it at onboarding.

    Attributes
    ----------
    iri : str
        For example ``"urn:epiform:core:v1:dataset:gencode-38-annotation-gtf"``.
    title : str
        A name for readers.
    release : int
        The release the file belongs to, for example ``38``.
    file_name : str
        The file's published name, for example
        ``"gencode.v38.annotation.gtf.gz"``.
    sha256 : str
        The SHA-256 of its bytes. A file is identified by this alone.
    size_bytes : int
        Its size.
    download_url : str
        Where it is published.
    validated : tuple of str
        The properties checked when the file was added, sorted, for example
        ``("ids-carry-version", "one-gene-per-transcript",
        "unique-transcript-ids")``.
    load_guarantee : str
        The guarantee in words, for certificates.
    lean_type : str
        The Lean type that states the guarantee, for example ``"G.Gtf 38"``.
    short_name : str
        A short name for comments in generated Lean, for example
        ``"GENCODE 38 annotation GTF"``.
    lean_assumes : tuple of str
        The assumptions ``lean_type`` mentions, as identifiers, sorted, for
        example ``("urn:epiform:core:v1:assumption:gencode",)``.
    """

    iri: str
    title: str
    release: int
    file_name: str
    sha256: str
    size_bytes: int
    download_url: str
    validated: tuple[str, ...]
    load_guarantee: str
    lean_type: str
    short_name: str
    lean_assumes: tuple[str, ...]
    full_name: str


@dataclass(frozen=True)
class LoadedTable:
    """One covered way of loading a trusted dataset, and what the table means.

    Attributes
    ----------
    iri : str
        For example ``"urn:epiform:core:v1:loaded:gencode-38-transcript-to-gene"``.
    dataset : str
        The identifier of the trusted dataset.
    loader : str
        The loader's operation name, for example ``"load_gtf"``.
    loader_params : CanonicalJson
        The reduced form of the loader's arguments, for example
        ``{"features":["transcript"],"keep_cols":["transcript_id","gene_id"]}``.
    kind : str
        The name of the meaning kind of the loaded table, for example
        ``"GencodeTranscriptToGene"``.
    roles : tuple of (str, str)
        Role name and column name, for example
        ``(("transcript", "transcript_id"), ("gene", "gene_id"))``.
    complete : bool
        Whether the table has a row for every key.
    lean_term : str
        The Lean term for the loaded table, for example ``"gtf.transcripts"``.
    """

    iri: str
    dataset: str
    loader: str
    loader_params: CanonicalJson
    kind: str
    roles: tuple[tuple[str, str], ...]
    complete: bool
    lean_term: str
    lean_binder: str


@dataclass(frozen=True)
class IdSystem:
    """A system of identifiers, across its releases.

    Attributes
    ----------
    iri : str
        For example ``"urn:epiform:core:v1:idsystem:gencode-transcript"``.
    title : str
        A name for readers.
    ids_carry_version : bool
        Whether every ID of the system carries a version, as in
        ``"ENST00000456328.2"``. Values without one are then rejected at
        load (spec P8).
    lean_type : str
        The Lean type of the system's IDs, with ``{release}`` where the
        release goes, for example ``"G.TxId {release}"``.
    member_name : str
        What one ID is called on a certificate, for example
        ``"GENCODE release {release} transcript ID"``.
    """

    iri: str
    title: str
    ids_carry_version: bool
    lean_type: str
    member_name: str


@dataclass(frozen=True)
class IdSet:
    """The IDs of one ID system in one release, as a recipe and a fingerprint.

    The IDs themselves are not in core. They are read from the trusted file
    named here, and the fingerprint shows they are the ones seen at
    onboarding.

    Attributes
    ----------
    iri : str
        For example ``"urn:epiform:core:v1:idset:gencode-38-transcript-ids"``.
    system : str
        The identifier of the ID system, for example
        ``"urn:epiform:core:v1:idsystem:gencode-transcript"``.
    release : int
        The release, for example ``38``.
    taken_from : str
        The identifier of the trusted dataset the IDs are read from.
    feature : str
        The GTF feature whose rows hold the IDs, for example ``"transcript"``.
    column : str
        The attribute that holds them, for example ``"transcript_id"``.
    size : int
        The number of IDs, for example ``237012``.
    fingerprint : str
        See `epiform.kb.sources.fingerprint`.
    lean_type : str
        The Lean type of the IDs, for example ``"G.TxId 38"``.
    """

    iri: str
    system: str
    release: int
    taken_from: str
    feature: str
    column: str
    size: int
    fingerprint: str
    lean_type: str


@dataclass(frozen=True)
class KeyRole:
    """A key column's role in a meaning kind.

    Attributes
    ----------
    name : str
        The role, for example ``"transcript"``.
    draws_from : str or None
        The identifier of the ID system the column's values belong to, when
        core enumerates it. ``None`` for a set core does not enumerate, such
        as a study's samples.
    """

    name: str
    draws_from: str | None


@dataclass(frozen=True)
class MeaningKind:
    """A predefined table meaning.

    Attributes
    ----------
    iri : str
        For example ``"urn:epiform:core:v1:kind:TxQuant"``.
    name : str
        The name users write, for example ``"TxQuant"``.
    key_roles : tuple of KeyRole
        The key roles, in the order of the Lean key type.
    value_roles : tuple of str
        The value roles, in the order of the Lean value type.
    lean_name : str
        The Lean expression behind the kind, with ``{release}`` where the
        meaning's release goes. For a kind a user attaches at load it is the
        type of the hypothesis, for example ``"TxQuant W"``; for a kind a
        user claims it is the meaning to reach, for example
        ``"W.geneTPM (G.geneOf {release})"``.
    guarantee : str
        What the kind says about a table, in words with the role names in
        braces.
    lean_assumes : tuple of str
        The assumptions ``lean_name`` mentions, as identifiers, sorted.
    lean_binder : str or None
        The name of the hypothesis for a table loaded with this kind, for
        example ``"quant"``. ``None`` for a kind that is not attached at
        load.
    holds : str or None
        What a file with this meaning holds, for a certificate, for example
        ``"transcript-level TPM"``. ``None`` for a kind that is not attached
        at load.
    """

    iri: str
    name: str
    key_roles: tuple[KeyRole, ...]
    value_roles: tuple[str, ...]
    lean_name: str
    guarantee: str
    lean_assumes: tuple[str, ...]
    lean_binder: str | None
    holds: str | None


@dataclass(frozen=True)
class Assumption:
    """Something the generated Lean takes as given, as a section variable.

    Two uses of the same assumption with the same release are the same
    variable. That rule is only right while a study has one set of samples.

    Attributes
    ----------
    iri : str
        For example ``"urn:epiform:core:v1:assumption:rna-molecules"``.
    variable : str
        The Lean variable's name, for example ``"W"``.
    binder : str
        The variable's declaration, with ``{release}`` where a release
        goes, for example ``"(W : RnaMolecules Sample (G.TxId {release}))"``.
        A declaration in braces is implicit: it is not passed when a
        definition is used.
    words : str or None
        What is assumed, as a sentence for the generated file's comment.
    lean_module : str or None
        The Lean module that defines what the declaration mentions, for
        example ``"Epiform.Domain.Rna.Tpm"``.
    depends_on : tuple of str
        The assumptions the declaration mentions, as identifiers, sorted.
    """

    iri: str
    variable: str
    binder: str
    words: str | None
    lean_module: str | None
    depends_on: tuple[str, ...]


@dataclass(frozen=True)
class Core:
    """One core release.

    Attributes
    ----------
    iri : str
        For example ``"urn:epiform:core:v1"``.
    datasets : tuple of TrustedDataset
    loaded_tables : tuple of LoadedTable
    id_systems : tuple of IdSystem
    id_sets : tuple of IdSet
    kinds : tuple of MeaningKind
    assumptions : tuple of Assumption
        Each sorted by identifier.
    """

    iri: str
    datasets: tuple[TrustedDataset, ...]
    loaded_tables: tuple[LoadedTable, ...]
    id_systems: tuple[IdSystem, ...]
    id_sets: tuple[IdSet, ...]
    kinds: tuple[MeaningKind, ...]
    assumptions: tuple[Assumption, ...]


def dataset_by_sha256(core: Core, sha256: str) -> TrustedDataset | None:
    """Identify a file by exact checksum.

    Parameters
    ----------
    core : Core
        The core release.
    sha256 : str
        The SHA-256 of the file's bytes.

    Returns
    -------
    TrustedDataset or None
        The dataset with that checksum, or ``None`` when core has none.
    """
    return next((d for d in core.datasets if d.sha256 == sha256), None)


def loaded_table(
    core: Core, dataset: str, loader: str, loader_params: CanonicalJson
) -> LoadedTable | None:
    """Find the entry for one way of loading a trusted dataset.

    Parameters
    ----------
    core : Core
        The core release.
    dataset : str
        The identifier of the trusted dataset.
    loader : str
        The loader's operation name, for example ``"load_gtf"``.
    loader_params : CanonicalJson
        The reduced form of the loader's arguments.

    Returns
    -------
    LoadedTable or None
        The entry, or ``None`` when this combination is not covered.
    """
    return next(
        (t for t in core.loaded_tables
         if (t.dataset, t.loader, t.loader_params) == (dataset, loader, loader_params)),
        None,
    )


def id_system(core: Core, iri: str) -> IdSystem | None:
    """Find an ID system by its identifier.

    Parameters
    ----------
    core : Core
        The core release.
    iri : str
        For example ``"urn:epiform:core:v1:idsystem:gencode-transcript"``.

    Returns
    -------
    IdSystem or None
        The entry, or ``None`` when core has none.
    """
    return next((s for s in core.id_systems if s.iri == iri), None)


def id_set(core: Core, system: str, release: int) -> IdSet | None:
    """Find the ID set of an ID system in a release.

    Parameters
    ----------
    core : Core
        The core release.
    system : str
        The identifier of the ID system.
    release : int
        The release, for example ``38``.

    Returns
    -------
    IdSet or None
        The entry, or ``None`` when core has none.
    """
    return next(
        (s for s in core.id_sets if (s.system, s.release) == (system, release)), None
    )


def kind(core: Core, name: str) -> MeaningKind | None:
    """Find a meaning kind by the name users write.

    Parameters
    ----------
    core : Core
        The core release.
    name : str
        For example ``"TxQuant"``.

    Returns
    -------
    MeaningKind or None
        The entry, or ``None`` when core has no such kind.
    """
    return next((k for k in core.kinds if k.name == name), None)


def read_core(release: str) -> Core:
    """Read a core release shipped with the library.

    Parameters
    ----------
    release : str
        The release name, for example ``"v1"``.

    Returns
    -------
    Core
        The release as typed values.

    Raises
    ------
    CoreError
        If the release does not exist or an entry lacks a statement.
    """
    source = resources.files("epiform.kb") / "releases" / f"{release}.nq"
    if not source.is_file():
        raise CoreError(f"no core release {release}")
    return parse_core(source.read_text(encoding="utf-8"), f"urn:epiform:core:{release}")


def _text(term: pox.NamedNode | pox.BlankNode | pox.Literal | pox.Triple) -> str:
    if isinstance(term, pox.Triple | pox.BlankNode):
        raise CoreError("core holds only named nodes and literals")
    return term.value


def parse_core(nquads: str, iri: str) -> Core:
    """Turn the N-Quads text of a core release into typed values.

    Parameters
    ----------
    nquads : str
        The text of the release file.
    iri : str
        The identifier of the release, which is also its named graph, for
        example ``"urn:epiform:core:v1"``.

    Returns
    -------
    Core
        The release as typed values.

    Raises
    ------
    CoreError
        If an entry lacks a statement or has one too many.
    """
    store = pox.Store()
    store.load(nquads, format=pox.RdfFormat.N_QUADS)
    graph = pox.NamedNode(iri)

    def values(subject: str, predicate: str) -> tuple[str, ...]:
        found = store.quads_for_pattern(pox.NamedNode(subject), pox.NamedNode(predicate), None, graph)
        return tuple(sorted(_text(q.object) for q in found))

    def one(subject: str, predicate: str) -> str:
        found = values(subject, predicate)
        if len(found) != 1:
            raise CoreError(f"{subject} has {len(found)} values for {predicate}")
        return found[0]

    def maybe(subject: str, predicate: str) -> str | None:
        found = values(subject, predicate)
        if len(found) > 1:
            raise CoreError(f"{subject} has {len(found)} values for {predicate}")
        return found[0] if found else None

    def of_type(type_iri: str) -> tuple[str, ...]:
        found = store.quads_for_pattern(None, pox.NamedNode(RDF_TYPE), pox.NamedNode(type_iri), graph)
        return tuple(sorted(_text(q.subject) for q in found))

    def dataset(d: str) -> TrustedDataset:
        file = one(d, DCAT + "distribution")
        return TrustedDataset(
            iri=d,
            title=one(d, DCTERMS + "title"),
            release=int(one(d, EF + "release")),
            file_name=one(file, EF + "fileName"),
            sha256=one(one(file, SPDX + "checksum"), SPDX + "checksumValue"),
            size_bytes=int(one(file, DCAT + "byteSize")),
            download_url=one(file, DCAT + "downloadURL"),
            validated=values(d, EF + "validated"),
            load_guarantee=one(d, EF + "loadGuarantee"),
            lean_type=one(d, EF + "leanType"),
            short_name=one(d, EF + "shortName"),
            lean_assumes=values(d, EF + "leanAssumes"),
            full_name=one(d, EF + "fullName"),
        )

    def roles_of(text: str) -> tuple[tuple[str, str], ...]:
        parsed: dict[str, str] = json.loads(text)
        return tuple(parsed.items())

    def table(t: str) -> LoadedTable:
        params: Json = json.loads(one(t, EF + "loaderParams"))
        return LoadedTable(
            iri=t,
            dataset=one(t, EF + "ofDataset"),
            loader=one(t, EF + "loader"),
            loader_params=canonical(params),
            kind=one(one(t, EF + "meaningKind"), EF + "kindName"),
            roles=roles_of(one(t, EF + "roles")),
            complete=one(t, EF + "complete") == "true",
            lean_term=one(t, EF + "leanTerm"),
            lean_binder=one(t, EF + "leanBinder"),
        )

    def system(s: str) -> IdSystem:
        return IdSystem(
            iri=s,
            title=one(s, DCTERMS + "title"),
            ids_carry_version=one(s, EF + "idsCarryVersion") == "true",
            lean_type=one(s, EF + "leanType"),
            member_name=one(s, EF + "memberName"),
        )

    def ids(s: str) -> IdSet:
        return IdSet(
            iri=s,
            system=one(s, EF + "ofSystem"),
            release=int(one(s, EF + "release")),
            taken_from=one(s, EF + "takenFrom"),
            feature=one(s, EF + "takenFromFeature"),
            column=one(s, EF + "takenFromColumn"),
            size=int(one(s, EF + "size")),
            fingerprint=one(s, EF + "fingerprint"),
            lean_type=one(s, EF + "leanType"),
        )

    def roles_in_order(k: str, predicate: str) -> tuple[str, ...]:
        return tuple(sorted(values(k, predicate), key=lambda r: int(one(r, EF + "position"))))

    def meaning_kind(k: str) -> MeaningKind:
        return MeaningKind(
            iri=k,
            name=one(k, EF + "kindName"),
            key_roles=tuple(
                KeyRole(one(r, EF + "roleName"), maybe(r, EF + "drawsFrom"))
                for r in roles_in_order(k, EF + "keyRole")
            ),
            value_roles=tuple(
                one(r, EF + "roleName") for r in roles_in_order(k, EF + "valueRole")
            ),
            lean_name=one(k, EF + "leanName"),
            guarantee=one(k, EF + "guarantee"),
            lean_assumes=values(k, EF + "leanAssumes"),
            lean_binder=maybe(k, EF + "leanBinder"),
            holds=maybe(k, EF + "holds"),
        )

    def assumption(a: str) -> Assumption:
        return Assumption(
            iri=a,
            variable=one(a, EF + "leanVariable"),
            binder=one(a, EF + "leanBinder"),
            words=maybe(a, EF + "words"),
            lean_module=maybe(a, EF + "leanModule"),
            depends_on=values(a, EF + "dependsOn"),
        )

    return Core(
        iri=iri,
        datasets=tuple(dataset(d) for d in of_type(DCAT + "Dataset")),
        loaded_tables=tuple(table(t) for t in of_type(EF + "LoadedTable")),
        id_systems=tuple(system(s) for s in of_type(EF + "IdSystem")),
        id_sets=tuple(ids(s) for s in of_type(EF + "IdSet")),
        kinds=tuple(meaning_kind(k) for k in of_type(EF + "MeaningKind")),
        assumptions=tuple(assumption(a) for a in of_type(EF + "LeanAssumption")),
    )
