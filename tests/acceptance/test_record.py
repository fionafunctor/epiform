"""Notebook to run record (spec cases A1 to A3; properties P5, P6)."""

import runpy
from pathlib import Path

import pytest

from .conftest import CASES, GOLDEN, golden_text, quads


def run_notebook(text: str, study_dir: Path) -> None:
    script = study_dir / "notebook.py"
    script.write_text(text, encoding="utf-8")
    runpy.run_path(str(script), run_name="__main__")


def record_of(study_dir: Path, run_name: str) -> str:
    return (study_dir / "runs" / run_name / "record.jsonld").read_text(encoding="utf-8")


@pytest.mark.parametrize("case", sorted(CASES))
def test_notebook_writes_the_golden_record(case: str, study_dir: Path) -> None:
    run_notebook(golden_text(case, "notebook.py"), study_dir)
    assert quads(record_of(study_dir, CASES[case])) == quads(golden_text(case, "run.jsonld"))


def test_no_data_values_or_paths_in_the_record(study_dir: Path) -> None:
    run_notebook(golden_text("a1", "notebook.py"), study_dir)
    record = record_of(study_dir, "a1-good")
    assert str(study_dir) not in record
    assert "ENST" not in record and "ENSG" not in record


REFACTORED = '''
import polars as pl
import epiform as ef

def load_map():
    return run.load_gtf("data/gencode.v38.annotation.gtf.gz",
                       features=["transcript"], keep_cols=["transcript_id", "gene_id"])

def load_quant():
    meaning = ef.DfMeaning(kind="TxQuant", release=38, complete=True,
                           roles={"sample": "sample", "transcript": "tx_id", "value": "tpm"})
    return run.load_parquet("data/quant.parquet", meaning=meaning)

def to_gene(quant, tx2gene):
    joined = quant.join(tx2gene, left_on="tx_id", right_on="transcript_id", how="left")
    summed = joined.group_by("sample", "gene_id").agg(pl.col("tpm").sum())
    return summed.with_columns(pl.col("tpm").log1p())

run = ef.start(study="tx2gene-demo", core="v1", name="a1-good")
gene = to_gene(load_quant(), load_map())
gene.claim(ef.DfMeaning(kind="Log1pGeneQuant", release=38,
                        roles={"sample": "sample", "gene": "gene_id", "value": "tpm"}))
run.finish()
'''


def test_p5_refactoring_leaves_the_record_unchanged(study_dir: Path) -> None:
    run_notebook(REFACTORED, study_dir)
    assert quads(record_of(study_dir, "a1-good")) == quads(golden_text("a1", "run.jsonld"))


def test_p6_repeating_a_step_adds_nothing(study_dir: Path) -> None:
    text = golden_text("a1", "notebook.py")
    step = text[text.index("gene = ("):text.index("gene.claim(")]
    assert step.strip().startswith("gene = (")
    repeated = text.replace(step, step + step)
    run_notebook(repeated, study_dir)
    assert quads(record_of(study_dir, "a1-good")) == quads(golden_text("a1", "run.jsonld"))


def test_reusing_a_run_name_is_an_error(study_dir: Path) -> None:
    run_notebook(golden_text("a1", "notebook.py"), study_dir)
    before = record_of(study_dir, "a1-good")
    with pytest.raises(Exception, match="a1-good"):
        run_notebook(golden_text("a1", "notebook.py"), study_dir)
    assert record_of(study_dir, "a1-good") == before


def test_golden_notebooks_exist() -> None:
    assert all((GOLDEN / case / "notebook.py").exists() for case in CASES)
