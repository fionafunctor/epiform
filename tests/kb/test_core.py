"""Core release v1, read into typed values."""

import pytest

from epiform.engine.ids import canonical
from epiform.kb import core as kb_core

V38 = "22020df0d3356e965868f4b193e89fa13e838b950a574349f7fcd461ac01c050"
V19 = "9909e8123a40eca090c3f8e501633f7cc65cd6c4adb83b95009745eca3564d70"
GTF_PARAMS = canonical({"features": ["transcript"], "keep_cols": ["transcript_id", "gene_id"]})
TRANSCRIPTS = "urn:epiform:core:v1:idsystem:gencode-transcript"


@pytest.fixture(scope="module")
def v1() -> kb_core.Core:
    return kb_core.read_core("v1")


def test_a_file_is_identified_by_its_checksum(v1: kb_core.Core) -> None:
    found = kb_core.dataset_by_sha256(v1, V38)
    assert found is not None
    assert found.iri == "urn:epiform:core:v1:dataset:gencode-38-annotation-gtf"
    assert (found.release, found.file_name) == (38, "gencode.v38.annotation.gtf.gz")
    assert found.size_bytes == 46556621
    assert found.lean_type == "G.Gtf 38"
    assert found.validated == (
        "ids-carry-version", "one-gene-per-transcript", "unique-transcript-ids")
    other = kb_core.dataset_by_sha256(v1, V19)
    assert other is not None and other.release == 19


def test_an_unknown_checksum_identifies_nothing(v1: kb_core.Core) -> None:
    assert kb_core.dataset_by_sha256(v1, "00" * 32) is None


def test_the_covered_way_of_loading_a_gtf_gives_its_meaning(v1: kb_core.Core) -> None:
    dataset = kb_core.dataset_by_sha256(v1, V38)
    assert dataset is not None
    table = kb_core.loaded_table(v1, dataset.iri, "load_gtf", GTF_PARAMS)
    assert table is not None
    assert table.kind == "GencodeTranscriptToGene"
    assert table.roles == (("transcript", "transcript_id"), ("gene", "gene_id"))
    assert table.complete is True
    assert table.lean_term == "gtf.transcripts"


def test_another_way_of_loading_is_not_covered(v1: kb_core.Core) -> None:
    dataset = kb_core.dataset_by_sha256(v1, V38)
    assert dataset is not None
    params = canonical({"features": ["exon"], "keep_cols": ["transcript_id", "gene_id"]})
    assert kb_core.loaded_table(v1, dataset.iri, "load_gtf", params) is None


def test_txquant_draws_its_transcripts_from_an_enumerated_set(v1: kb_core.Core) -> None:
    kind = kb_core.kind(v1, "TxQuant")
    assert kind is not None
    assert kind.key_roles == (
        kb_core.KeyRole("sample", None), kb_core.KeyRole("transcript", TRANSCRIPTS))
    assert kind.value_roles == ("value",)
    ids = kb_core.id_set(v1, TRANSCRIPTS, 38)
    assert ids is not None
    assert (ids.size, ids.feature, ids.column) == (237012, "transcript", "transcript_id")
    assert ids.taken_from == "urn:epiform:core:v1:dataset:gencode-38-annotation-gtf"
    assert ids.lean_type == "G.TxId 38"
    assert len(ids.fingerprint) == 64


def test_unknown_names_find_nothing(v1: kb_core.Core) -> None:
    assert kb_core.kind(v1, "NoSuchKind") is None
    assert kb_core.id_set(v1, TRANSCRIPTS, 99) is None


def test_a_missing_release_is_an_error() -> None:
    with pytest.raises(kb_core.CoreError):
        kb_core.read_core("v0")


def test_an_entry_that_lacks_a_statement_is_an_error() -> None:
    graph = "<urn:epiform:core:v1>"
    text = (
        "<urn:x:kind> <http://www.w3.org/1999/02/22-rdf-syntax-ns#type> "
        f"<urn:epiform:vocab:MeaningKind> {graph} .\n"
        f'<urn:x:kind> <urn:epiform:vocab:kindName> "Half" {graph} .\n'
    )
    with pytest.raises(kb_core.CoreError, match="leanName"):
        kb_core.parse_core(text, "urn:epiform:core:v1")


def test_an_id_system_says_whether_its_ids_carry_a_version(v1: kb_core.Core) -> None:
    system = kb_core.id_system(v1, TRANSCRIPTS)
    assert system is not None and system.ids_carry_version
    assert kb_core.id_system(v1, "urn:epiform:core:v1:idsystem:none") is None
