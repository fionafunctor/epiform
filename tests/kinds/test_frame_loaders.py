"""The loaders, on the demo's real files, against the golden record of A1."""

import json
from pathlib import Path

import pytest

import epiform as ef
from epiform.engine import session

STUDY = Path(__file__).parents[2] / "examples" / "tx2gene"
GOLDEN = STUDY / "golden" / "a1" / "run.jsonld"
MEANING = ef.DfMeaning(
    kind="TxQuant",
    release=38,
    roles={"sample": "sample", "transcript": "tx_id", "value": "tpm"},
    complete=True,
)


@pytest.fixture
def in_study(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(STUDY)


def golden_ids_before_the_join() -> list[str]:
    graph = json.loads(GOLDEN.read_text())["@graph"]
    identifiers = [node["@id"] for node in graph]
    first_join = next(i for i, node in enumerate(graph) if node.get("op") == "join")
    return identifiers[1:first_join]


def test_the_two_loads_record_the_golden_nodes_in_the_golden_order(in_study: None) -> None:
    ef.start(study="tx2gene-demo", core="v1", name="a1-good")
    tx2gene = ef.load_gtf(
        "data/gencode.v38.annotation.gtf.gz",
        features=["transcript"],
        keep_cols=["transcript_id", "gene_id"],
    )
    quant = ef.load_parquet("data/quant.parquet", meaning=MEANING)
    ended = session.end()
    assert [node.iri for node in ended.ledger.nodes] == golden_ids_before_the_join()
    assert tx2gene.data.columns == ["transcript_id", "gene_id"]
    assert tx2gene.data.height == 237012
    assert quant.data.columns == ["sample", "tx_id", "tpm"]


def test_a_file_core_does_not_know_is_not_loaded_as_a_gtf(
    in_study: None, tmp_path: Path
) -> None:
    stranger = tmp_path / "stranger.gtf.gz"
    stranger.write_bytes(b"not a trusted file")
    ef.start(study="tx2gene-demo", core="v1", name="stranger")
    with pytest.raises(ef.UnidentifiedFileError):
        ef.load_gtf(stranger, features=["transcript"], keep_cols=["transcript_id", "gene_id"])
    session.end()


def test_a_way_of_loading_core_gives_no_meaning_for_is_refused(in_study: None) -> None:
    ef.start(study="tx2gene-demo", core="v1", name="uncovered")
    with pytest.raises(ef.UncoveredLoadError):
        ef.load_gtf("data/gencode.v38.annotation.gtf.gz", features=["exon"],
                    keep_cols=["transcript_id", "gene_id"])
    session.end()


def test_a_meaning_with_the_wrong_roles_or_kind_is_refused(in_study: None) -> None:
    ef.start(study="tx2gene-demo", core="v1", name="wrong-roles")
    with pytest.raises(ef.MeaningError):
        ef.load_parquet("data/quant.parquet", meaning=ef.DfMeaning(
            kind="TxQuant", release=38, roles={"sample": "sample", "value": "tpm"}))
    with pytest.raises(ef.MeaningError):
        ef.load_parquet("data/quant.parquet", meaning=ef.DfMeaning(
            kind="NoSuchKind", release=38, roles={"sample": "sample"}))
    session.end()


def test_loading_needs_a_run() -> None:
    with pytest.raises(ef.NoActiveRunError):
        ef.load_parquet(STUDY / "data" / "quant.parquet", meaning=MEANING)
