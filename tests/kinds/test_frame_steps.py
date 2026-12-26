"""The steps on a frame, on the demo's real files, against the golden records."""

import json
from pathlib import Path

import polars as pl
import pytest

import epiform as ef
from epiform.engine import nodes

STUDY = Path(__file__).parents[2] / "examples" / "tx2gene"
QUANT = ef.DfMeaning(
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


def run_golden_notebook(case: str) -> ef.Run:
    """Run a golden notebook up to, and not including, ``run.finish()``."""
    text = (STUDY / "golden" / case / "notebook.py").read_text()
    names: dict[str, object] = {}
    exec(text.replace("run.finish()", ""), names)
    run = names["run"]
    assert isinstance(run, ef.Run)
    return run


def golden_ids(case: str) -> list[str]:
    graph = json.loads((STUDY / "golden" / case / "run.jsonld").read_text())["@graph"]
    return [node["@id"] for node in graph][1:]


@pytest.mark.parametrize("case", ["a1", "a2", "a3"])
def test_a_golden_notebook_records_the_golden_nodes_in_the_golden_order(
    case: str, in_study: None
) -> None:
    run = run_golden_notebook(case)
    assert [node.iri for node in run.session.ledger.nodes] == golden_ids(case)


def join_checks(run: ef.Run) -> dict[str, tuple[str, int]]:
    joins = {
        node.iri for node in run.session.ledger.nodes
        if isinstance(node, nodes.Operation) and node.op == "join"
    }
    return {
        node.check: (node.result, node.count)
        for node in run.session.ledger.nodes
        if isinstance(node, nodes.Check) and node.about in joins
    }


def test_the_join_checks_pass_when_releases_match(in_study: None) -> None:
    assert join_checks(run_golden_notebook("a1")) == {
        "right-key-unique-and-non-null": ("pass", 0),
        "left-keys-found-in-right": ("pass", 0),
    }


def test_a_release_mismatch_is_recorded_as_a_failed_check_and_the_run_goes_on(
    in_study: None,
) -> None:
    assert join_checks(run_golden_notebook("a3")) == {
        "right-key-unique-and-non-null": ("pass", 0),
        "left-keys-found-in-right": ("fail", 152988),
    }


@pytest.fixture
def loaded(in_study: None) -> tuple[ef.Frame, ef.Frame]:
    run = ef.start(study="tx2gene-demo", core="v1", name="steps")
    tx2gene = run.load_gtf("data/gencode.v38.annotation.gtf.gz",
                           features=["transcript"], keep_cols=["transcript_id", "gene_id"])
    return run.load_parquet("data/quant.parquet", meaning=QUANT), tx2gene


def test_the_joined_and_grouped_tables_have_the_expected_columns(
    loaded: tuple[ef.Frame, ef.Frame],
) -> None:
    quant, tx2gene = loaded
    joined = quant.join(tx2gene, left_on="tx_id", right_on="transcript_id")
    assert joined.data.columns == ["sample", "tx_id", "tpm", "gene_id"]
    assert joined.data.height == quant.data.height
    gene = joined.group_by("sample", "gene_id").agg(pl.col("tpm").sum())
    assert gene.data.columns == ["sample", "gene_id", "tpm"]
    totals = gene.data.group_by("sample").agg(pl.col("tpm").sum())
    assert all(abs(total - 1e6) < 1e-3 for total in totals["tpm"])


def test_steps_outside_the_rules_are_refused_and_record_nothing(
    loaded: tuple[ef.Frame, ef.Frame],
) -> None:
    quant, tx2gene = loaded
    before = quant.recorder.session.ledger
    with pytest.raises(ef.UncoveredOperationError):
        quant.join(tx2gene, left_on="tx_id", right_on="transcript_id", how="inner")
    with pytest.raises(ef.UncoveredOperationError):
        quant.join(tx2gene, left_on="tx_id", right_on="gene_id")
    with pytest.raises(ef.UncoveredOperationError):
        tx2gene.join(quant, left_on="transcript_id", right_on="tx_id")
    with pytest.raises(ef.UncoveredOperationError):
        quant.group_by("sample").agg(pl.col("tpm").max())
    with pytest.raises(ef.UncoveredOperationError):
        quant.group_by("sample").agg(pl.col("tx_id").sum())
    with pytest.raises(ef.UncoveredOperationError):
        quant.group_by("sample").agg(pl.col("tpm").sum(), pl.col("tpm").mean())
    with pytest.raises(ef.UncoveredOperationError):
        quant.with_columns(pl.col("tpm") * 2)
    with pytest.raises(AttributeError):
        quant.sort("tpm")  # type: ignore[attr-defined]  # the point: no such method
    assert quant.recorder.session.ledger == before


def test_rewriting_an_id_column_is_an_undeclared_operation(
    loaded: tuple[ef.Frame, ef.Frame],
) -> None:
    quant, tx2gene = loaded
    with pytest.raises(ef.UndeclaredIdOperationError) as raised:
        quant.with_columns(pl.col("tx_id").str.replace(r"\.\d+$", ""))
    assert raised.value.column == "tx_id"
    joined = quant.join(tx2gene, left_on="tx_id", right_on="transcript_id")
    with pytest.raises(ef.UndeclaredIdOperationError):
        joined.with_columns(pl.col("tx_id").str.to_lowercase().alias("other"))


def test_a_claim_must_fit_core_and_the_table(loaded: tuple[ef.Frame, ef.Frame]) -> None:
    quant, _ = loaded
    roles = {"sample": "sample", "gene": "gene_id", "value": "tpm"}
    with pytest.raises(ef.MeaningError):
        quant.claim(ef.DfMeaning(kind="GeneQuant", release=38, roles=roles))
    with pytest.raises(ef.MeaningError):
        quant.claim(ef.DfMeaning(kind="NoSuchKind", release=38, roles=roles))


def test_frames_of_different_runs_do_not_join(loaded: tuple[ef.Frame, ef.Frame]) -> None:
    quant, _ = loaded
    other = ef.start(study="tx2gene-demo", core="v1", name="other")
    tx2gene = other.load_gtf("data/gencode.v38.annotation.gtf.gz",
                             features=["transcript"], keep_cols=["transcript_id", "gene_id"])
    with pytest.raises(ValueError):
        quant.join(tx2gene, left_on="tx_id", right_on="transcript_id")


def test_log1p_of_a_value_column_is_recorded_as_a_rewrite(loaded: tuple[ef.Frame, ef.Frame]) -> None:
    quant, tx2gene = loaded
    logged = quant.with_columns(pl.col("tpm").log1p())
    operation = [n for n in logged.recorder.session.ledger.nodes
                 if isinstance(n, nodes.Operation) and n.op == "with_columns"]
    assert len(operation) == 1
    assert json.loads(operation[0].params) == {
        "exprs": [{"output": "tpm", "function": "log1p", "column": "tpm"}]}
    assert logged.data["tpm"].to_list() == quant.data["tpm"].log1p().to_list()
    assert logged.data.columns == quant.data.columns


def test_other_rewrites_are_still_refused(loaded: tuple[ef.Frame, ef.Frame]) -> None:
    quant, tx2gene = loaded
    before = quant.recorder.session.ledger
    for expr in (
        (pl.col("tpm") + 1).log(),               # the same number, written another way
        pl.col("tpm").log1p().alias("log_tpm"),  # a new column
        pl.col("tpm").log(),
        pl.col("tpm").log1p() * 2,
    ):
        with pytest.raises(ef.UncoveredOperationError):
            quant.with_columns(expr)
    with pytest.raises(ef.UncoveredOperationError):
        quant.with_columns(pl.col("tpm").log1p(), pl.col("tpm").log1p())
    with pytest.raises(ef.UncoveredOperationError):
        quant.with_columns(pl.col("sample").log1p())  # a key column
    assert quant.recorder.session.ledger == before
