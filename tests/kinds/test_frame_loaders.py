"""The loaders, on the demo's real files, against the golden record of A1."""

import json
from pathlib import Path

import pytest

import epiform as ef

STUDY = Path(__file__).parents[2] / "examples" / "tx2gene"
GOLDEN = STUDY / "golden" / "a1" / "run.jsonld"
MEANING = ef.DfMeaning(
    kind="TxQuant",
    release=38,
    roles={"sample": "sample", "transcript": "tx_id", "value": "tpm"},
    complete=True,
)


@pytest.fixture
def in_study(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Work in an empty study folder whose ``data`` folder holds the real inputs."""
    (tmp_path / "data").symlink_to(STUDY / "data")
    monkeypatch.chdir(tmp_path)


def golden_ids_before_the_join() -> list[str]:
    graph = json.loads(GOLDEN.read_text())["@graph"]
    identifiers = [node["@id"] for node in graph]
    first_join = next(i for i, node in enumerate(graph) if node.get("op") == "join")
    return identifiers[1:first_join]


def test_the_two_loads_record_the_golden_nodes_in_the_golden_order(in_study: None) -> None:
    run = ef.start(study="tx2gene-demo", core="v1", name="a1-good")
    tx2gene = run.load_gtf(
        "data/gencode.v38.annotation.gtf.gz",
        features=["transcript"],
        keep_cols=["transcript_id", "gene_id"],
    )
    quant = run.load_parquet("data/quant.parquet", meaning=MEANING)
    assert [node.iri for node in run.session.ledger.nodes] == golden_ids_before_the_join()
    assert tx2gene.data.columns == ["transcript_id", "gene_id"]
    assert tx2gene.data.height == 237012
    assert quant.data.columns == ["sample", "tx_id", "tpm"]


def test_a_file_core_does_not_know_is_not_loaded_as_a_gtf(
    in_study: None, tmp_path: Path
) -> None:
    stranger = tmp_path / "stranger.gtf.gz"
    stranger.write_bytes(b"not a trusted file")
    run = ef.start(study="tx2gene-demo", core="v1", name="stranger")
    with pytest.raises(ef.UnidentifiedFileError):
        run.load_gtf(stranger, features=["transcript"], keep_cols=["transcript_id", "gene_id"])
    assert run.session.ledger.nodes == ()


def test_a_way_of_loading_core_gives_no_meaning_for_is_refused(in_study: None) -> None:
    run = ef.start(study="tx2gene-demo", core="v1", name="uncovered")
    with pytest.raises(ef.UncoveredLoadError):
        run.load_gtf("data/gencode.v38.annotation.gtf.gz", features=["exon"],
                     keep_cols=["transcript_id", "gene_id"])


def test_a_meaning_with_the_wrong_roles_or_kind_is_refused(in_study: None) -> None:
    run = ef.start(study="tx2gene-demo", core="v1", name="wrong-roles")
    with pytest.raises(ef.MeaningError):
        run.load_parquet("data/quant.parquet", meaning=ef.DfMeaning(
            kind="TxQuant", release=38, roles={"sample": "sample", "value": "tpm"}))
    with pytest.raises(ef.MeaningError):
        run.load_parquet("data/quant.parquet", meaning=ef.DfMeaning(
            kind="NoSuchKind", release=38, roles={"sample": "sample"}))


def test_two_runs_in_one_process_keep_separate_records(in_study: None) -> None:
    one = ef.start(study="tx2gene-demo", core="v1", name="one")
    two = ef.start(study="tx2gene-demo", core="v1", name="two")
    one.load_parquet("data/quant.parquet", meaning=MEANING)
    assert two.session.ledger.nodes == ()
    assert len(one.session.ledger.nodes) == 8
