"""Bad inputs (spec cases I4 and I6; properties P3 and P8).

The inputs are small made-up quantification files written by each test. The
annotation is the real GENCODE 38 file.
"""

from pathlib import Path

import polars as pl
import pyoxigraph as pox
import pytest

import epiform as ef

from .conftest import golden_text
from .test_record import record_of, run_notebook

REAL_V38 = ("ENST00000456328.2", "ENST00000450305.2", "ENST00000488147.1")
NOT_IN_V38 = ("ENST00099999991.1", "ENST00099999992.1")

NOTEBOOK = '''
import polars as pl
import epiform as ef

run = ef.start(study="tx2gene-demo", core="v1", name="{name}")
tx2gene = ef.load_gtf("data/gencode.v38.annotation.gtf.gz",
                      features=["transcript"], keep_cols=["transcript_id", "gene_id"])
quant = ef.load_parquet("small_quant.parquet", meaning=ef.DfMeaning(
    kind="TxQuant", release=38, complete=True,
    roles={{"sample": "sample", "transcript": "tx_id", "value": "tpm"}}))
gene = (quant.join(tx2gene, left_on="tx_id", right_on="transcript_id", how="left")
        .group_by("sample", "gene_id").agg(pl.col("tpm").sum()))
gene.claim(ef.DfMeaning(kind="GeneQuant", release=38,
                        roles={{"sample": "sample", "gene": "gene_id", "value": "tpm"}}))
run.finish()
'''


def write_quant(study_dir: Path, tx_ids: tuple[str, ...]) -> None:
    """Two samples, every transcript in both, values adding to one million."""
    share = 1_000_000 / len(tx_ids)
    rows = [(s, t, share) for s in ("S01", "S02") for t in tx_ids]
    pl.DataFrame(rows, schema=["sample", "tx_id", "tpm"], orient="row").write_parquet(
        study_dir / "small_quant.parquet"
    )


def checks(record_jsonld: str) -> dict[str, tuple[str, int]]:
    """Each run-time check in a record: property -> (result, count)."""
    store = pox.Store()
    store.load(record_jsonld, format=pox.RdfFormat.JSON_LD)
    found = store.query(
        "PREFIX ef: <urn:epiform:vocab:> "
        "SELECT ?p ?r ?c WHERE { GRAPH ?g { "
        "?x a ef:Check ; ef:property ?p ; ef:result ?r ; ef:count ?c } }"
    )
    assert isinstance(found, pox.QuerySolutions)
    return {s["p"].value: (s["r"].value, int(s["c"].value)) for s in found}


def test_checks_helper_reads_the_golden_records() -> None:
    assert checks(golden_text("a1", "run.jsonld")) == {
        "P2": ("pass", 0), "P3": ("pass", 0), "P8": ("pass", 0)}
    assert checks(golden_text("a3", "run.jsonld"))["P3"] == ("fail", 152988)


def test_i4_missing_transcripts_are_counted_in_the_record(study_dir: Path) -> None:
    write_quant(study_dir, REAL_V38 + NOT_IN_V38)
    run_notebook(NOTEBOOK.format(name="i4-missing"), study_dir)
    found = checks(record_of(study_dir, "i4-missing"))
    assert found["P3"] == ("fail", len(NOT_IN_V38))
    assert found["P2"] == ("pass", 0)
    assert found["P8"] == ("pass", 0)


def test_i6_ids_without_versions_are_rejected_at_load(study_dir: Path) -> None:
    write_quant(study_dir, tuple(t.split(".")[0] for t in REAL_V38))
    with pytest.raises(ef.UnversionedIdError, match="tx_id"):
        run_notebook(NOTEBOOK.format(name="i6-unversioned"), study_dir)
