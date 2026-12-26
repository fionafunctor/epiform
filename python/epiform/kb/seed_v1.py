"""The seed script for core release ``v1``.

Onboarding happens here. Each GENCODE annotation file is checked against its
published checksum and validated as a trusted source, and the statements core
makes about it are written out. The result is the release file
``python/epiform/kb/releases/v1.nq``.

Run from the repository root, with the input files in place
(``examples/tx2gene/README.md``)::

    uv run python -m epiform.kb.seed_v1 examples/tx2gene/data
"""

import hashlib
import sys
from pathlib import Path

import pyoxigraph as pox

from epiform.engine.ids import Json, canonical
from epiform.kb.core import DCAT, DCTERMS, EF, RDF_TYPE, SPDX
from epiform.kb.sources import fingerprint, transcript_rows, validate_gtf_source

CORE = "urn:epiform:core:v1"
XSD_INTEGER = pox.NamedNode("http://www.w3.org/2001/XMLSchema#integer")
XSD_BOOLEAN = pox.NamedNode("http://www.w3.org/2001/XMLSchema#boolean")
SEE_ALSO = "http://www.w3.org/2000/01/rdf-schema#seeAlso"
GENCODE_FTP = "https://ftp.ebi.ac.uk/pub/databases/gencode/Gencode_human"

PUBLISHED_SHA256 = {
    38: "22020df0d3356e965868f4b193e89fa13e838b950a574349f7fcd461ac01c050",
    19: "9909e8123a40eca090c3f8e501633f7cc65cd6c4adb83b95009745eca3564d70",
}
"""The checksum each release's GTF must have to be onboarded."""

VALIDATED = ("ids-carry-version", "one-gene-per-transcript", "unique-transcript-ids")

type Statement = tuple[str, str, str | int | bool | pox.NamedNode]
"""Subject, predicate, and a value: text, a number, a truth value or a link."""


def _file_name(release: int) -> str:
    return f"gencode.v{release}.annotation.gtf.gz"


def _dataset(release: int) -> str:
    return f"{CORE}:dataset:gencode-{release}-annotation-gtf"


def _link(iri: str) -> pox.NamedNode:
    return pox.NamedNode(iri)


def _json(value: Json) -> str:
    return canonical(value)


def dataset_statements(release: int, path: Path) -> tuple[Statement, ...]:
    """Onboard one GENCODE annotation file.

    Parameters
    ----------
    release : int
        The GENCODE release, ``38`` or ``19``.
    path : Path
        The downloaded file.

    Returns
    -------
    tuple of Statement
        What core says about the file, about the transcript-to-gene table
        loaded from it, and, for release 38, about its transcript ID set.

    Raises
    ------
    ValueError
        If the file does not have the published checksum.
    epiform.kb.sources.SourceValidationError
        If the file lacks a property core relies on.
    """
    data = path.read_bytes()
    sha256 = hashlib.sha256(data).hexdigest()
    if sha256 != PUBLISHED_SHA256[release]:
        raise ValueError(f"{path.name} does not have the published checksum")
    validate_gtf_source(path)

    d = _dataset(release)
    file, checksum = f"{d}:file", f"{d}:file:sha256"
    table = f"{CORE}:loaded:gencode-{release}-transcript-to-gene"
    statements: list[Statement] = [
        (d, RDF_TYPE, _link(DCAT + "Dataset")),
        (d, DCTERMS + "title", f"GENCODE human annotation, release {release} (GTF)"),
        (d, EF + "shortName", f"GENCODE {release} annotation GTF"),
        (d, EF + "fullName", f"GENCODE release {release} annotation GTF"),
        (d, DCAT + "version", str(release)),
        (d, EF + "release", release),
        (d, DCAT + "distribution", _link(file)),
        (d, EF + "loadGuarantee",
         f"one transcript row for every release {release} transcript, each with its gene"),
        (d, EF + "leanType", f"G.Gtf {release}"),
        (d, EF + "leanAssumes", _link(f"{CORE}:assumption:gencode")),
        *((d, EF + "validated", name) for name in VALIDATED),
        (file, RDF_TYPE, _link(DCAT + "Distribution")),
        (file, EF + "fileName", _file_name(release)),
        (file, DCAT + "byteSize", len(data)),
        (file, DCAT + "downloadURL",
         _link(f"{GENCODE_FTP}/release_{release}/{_file_name(release)}")),
        (file, SPDX + "checksum", _link(checksum)),
        (checksum, RDF_TYPE, _link(SPDX + "Checksum")),
        (checksum, SPDX + "algorithm", _link(SPDX + "checksumAlgorithm_sha256")),
        (checksum, SPDX + "checksumValue", sha256),
        (table, RDF_TYPE, _link(EF + "LoadedTable")),
        (table, EF + "ofDataset", _link(d)),
        (table, EF + "loader", "load_gtf"),
        (table, EF + "loaderParams",
         _json({"features": ["transcript"], "keep_cols": ["transcript_id", "gene_id"]})),
        (table, EF + "meaningKind", _link(f"{CORE}:kind:GencodeTranscriptToGene")),
        (table, EF + "roles", '{"transcript":"transcript_id","gene":"gene_id"}'),
        (table, EF + "complete", True),
        (table, EF + "leanBinder", "gtf"),
        (table, EF + "leanTerm", "gtf.transcripts"),
    ]
    if release == 38:
        identifiers = frozenset(t for t, _ in transcript_rows(path))
        s = f"{CORE}:idset:gencode-{release}-transcript-ids"
        statements += [
            (s, RDF_TYPE, _link(EF + "IdSet")),
            (s, EF + "ofSystem", _link(f"{CORE}:idsystem:gencode-transcript")),
            (s, EF + "release", release),
            (s, EF + "takenFrom", _link(d)),
            (s, EF + "takenFromFeature", "transcript"),
            (s, EF + "takenFromColumn", "transcript_id"),
            (s, EF + "size", len(identifiers)),
            (s, EF + "fingerprint", fingerprint(identifiers)),
            (s, EF + "leanType", f"G.TxId {release}"),
        ]
    return tuple(statements)


def _kind(
    name: str, key_roles: tuple[tuple[str, str | None], ...], value_role: str,
    lean_name: str, guarantee: str, assumes: tuple[str, ...], binder: str | None = None,
    holds: str | None = None,
) -> tuple[Statement, ...]:
    k = f"{CORE}:kind:{name}"
    statements: list[Statement] = [
        (k, RDF_TYPE, _link(EF + "MeaningKind")),
        (k, EF + "kindName", name),
        (k, EF + "leanName", lean_name),
        (k, EF + "guarantee", guarantee),
        *((k, EF + "leanAssumes", _link(f"{CORE}:assumption:{a}")) for a in assumes),
    ]
    if binder is not None:
        statements.append((k, EF + "leanBinder", binder))
    if holds is not None:
        statements.append((k, EF + "holds", holds))
    for position, (role, draws_from) in enumerate(key_roles):
        r = f"{k}:role:{role}"
        statements += [(k, EF + "keyRole", _link(r)), (r, EF + "roleName", role),
                       (r, EF + "position", position)]
        if draws_from is not None:
            statements.append((r, EF + "drawsFrom", _link(draws_from)))
    r = f"{k}:role:{value_role}"
    statements += [(k, EF + "valueRole", _link(r)), (r, EF + "roleName", value_role),
                   (r, EF + "position", 0)]
    return tuple(statements)


def _assumption(
    slug: str, variable: str, binder: str, words: str | None = None,
    module: str | None = None, depends_on: tuple[str, ...] = (),
) -> tuple[Statement, ...]:
    a = f"{CORE}:assumption:{slug}"
    statements: list[Statement] = [
        (a, RDF_TYPE, _link(EF + "LeanAssumption")),
        (a, EF + "leanVariable", variable),
        (a, EF + "leanBinder", binder),
        *((a, EF + "dependsOn", _link(f"{CORE}:assumption:{d}")) for d in depends_on),
    ]
    if words is not None:
        statements.append((a, EF + "words", words))
    if module is not None:
        statements.append((a, EF + "leanModule", module))
    return tuple(statements)


def vocabulary_statements() -> tuple[Statement, ...]:
    """What core says that does not depend on any file.

    Returns
    -------
    tuple of Statement
        The transcript ID system, the three assumptions the generated Lean
        states, and the four meaning kinds of the demo.
    """
    system = f"{CORE}:idsystem:gencode-transcript"
    return (
        (system, RDF_TYPE, _link(EF + "IdSystem")),
        (system, DCTERMS + "title", "GENCODE transcript IDs, with version"),
        (system, EF + "identifies", _link(EF + "Transcript")),
        (system, EF + "idsCarryVersion", True),
        (system, EF + "leanType", "G.TxId {release}"),
        (system, EF + "memberName", "GENCODE release {release} transcript ID"),
        (EF + "Transcript", SEE_ALSO, _link("http://purl.obolibrary.org/obo/SO_0000673")),
        *_assumption("gencode", "G", "(G : Gencode)", "`G`: GENCODE as published.",
                     "Epiform.Source.Gencode.Gtf"),
        *_assumption("samples", "Sample", "{Sample : Type}"),
        *_assumption("rna-molecules", "W", "(W : RnaMolecules Sample (G.TxId {release}))",
                     "`W`: the RNA molecules in the study's samples, with transcripts as "
                     "GENCODE release {release} defines them.",
                     "Epiform.Domain.Rna.Tpm", ("gencode", "samples")),
        *_kind("TxQuant", (("sample", None), ("transcript", system)), "value",
               "TxQuant W",
               "column {value} is the TPM of transcript {transcript} in sample {sample}",
               ("rna-molecules",), "quant", "transcript-level TPM"),
        *_kind("GeneQuant", (("sample", None), ("gene", None)), "value",
               "W.geneTPM (G.geneOf {release})",
               "column {value} is the TPM of gene {gene} in sample {sample}",
               ("gencode", "rna-molecules")),
        *_kind("Log1pGeneQuant", (("sample", None), ("gene", None)), "value",
               "fun p => Real.log (1 + (W.geneTPM (G.geneOf {release}) p : ℝ))",
               "column {value} is log(1 + TPM) of gene {gene} in sample {sample}",
               ("gencode", "rna-molecules")),
        *_kind("GencodeTranscriptToGene", (("transcript", system),), "gene",
               "G.geneOf {release}",
               "column {gene} is the gene of transcript {transcript}",
               ("gencode",)),
    )


def to_nquads(statements: tuple[Statement, ...]) -> str:
    """Write statements as the text of a release file.

    Parameters
    ----------
    statements : tuple of Statement
        The statements of the release.

    Returns
    -------
    str
        N-Quads in the release's named graph, one statement per line, the
        lines sorted. The same statements always give the same text.
    """
    graph = pox.NamedNode(CORE)

    def term(value: str | int | bool | pox.NamedNode) -> pox.NamedNode | pox.Literal:
        if isinstance(value, pox.NamedNode):
            return value
        if isinstance(value, bool):
            return pox.Literal("true" if value else "false", datatype=XSD_BOOLEAN)
        if isinstance(value, int):
            return pox.Literal(str(value), datatype=XSD_INTEGER)
        return pox.Literal(value)

    quads = [pox.Quad(pox.NamedNode(s), pox.NamedNode(p), term(o), graph)
             for s, p, o in statements]
    text = pox.serialize(quads, format=pox.RdfFormat.N_QUADS)
    assert text is not None
    return "".join(sorted(set(text.decode("utf-8").splitlines(keepends=True))))


def build(data_dir: Path) -> str:
    """Build core release ``v1`` from the downloaded input files.

    Parameters
    ----------
    data_dir : Path
        The folder that holds both GENCODE annotation files.

    Returns
    -------
    str
        The text of the release file.
    """
    statements = vocabulary_statements()
    for release in (38, 19):
        statements += dataset_statements(release, data_dir / _file_name(release))
    return to_nquads(statements)


if __name__ == "__main__":
    out = Path(__file__).parent / "releases" / "v1.nq"
    out.write_text(build(Path(sys.argv[1])), encoding="utf-8")
    print(f"wrote {out}")
