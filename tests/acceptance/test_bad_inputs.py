"""Bad inputs (spec cases I3 to I6; properties P2, P3, P8, P9, P20).

A meaning is checked when it is attached, so a bad quantification file is an
error at load. A bad annotation file is refused when it is validated as a
trusted source. The annotation used by the notebooks is the real GENCODE 38
file.
"""

import gzip
from pathlib import Path

import polars as pl
import pyoxigraph as pox
import pytest

import epiform as ef
from epiform import kb

from .conftest import golden_text
from .test_record import run_notebook

REAL_V38 = ("ENST00000456328.2", "ENST00000450305.2", "ENST00000488147.1")
NOT_IN_V38 = ("ENST00099999991.1", "ENST00099999992.1")

NOTEBOOK = '''
import polars as pl
import epiform as ef

run = ef.start(study="tx2gene-demo", core="v1", name="{name}")
quant = run.load_parquet("made_up_quant.parquet", meaning=ef.DfMeaning(
    kind="TxQuant", release=38, complete=True,
    roles={{"sample": "sample", "transcript": "tx_id", "value": "tpm"}}))
run.finish()
'''


def write_small_quant(study_dir: Path, tx_ids: tuple[str, ...]) -> None:
    """Two samples, every listed transcript in both."""
    share = 1_000_000 / len(tx_ids)
    rows = [(s, t, share) for s in ("S01", "S02") for t in tx_ids]
    pl.DataFrame(rows, schema=["sample", "tx_id", "tpm"], orient="row").write_parquet(
        study_dir / "made_up_quant.parquet"
    )


def real_quant(study_dir: Path) -> pl.DataFrame:
    return pl.read_parquet(study_dir / "data" / "quant.parquet")


def checks(record_jsonld: str) -> dict[str, tuple[str, int]]:
    """Each run-time check in a record: check name -> (result, count)."""
    store = pox.Store()
    store.load(record_jsonld, format=pox.RdfFormat.JSON_LD)
    found = store.query(
        "PREFIX ef: <urn:epiform:vocab:> "
        "SELECT ?n ?r ?c WHERE { GRAPH ?g { "
        "?x a ef:Check ; ef:check ?n ; ef:result ?r ; ef:count ?c } }"
    )
    assert isinstance(found, pox.QuerySolutions)
    return {s["n"].value: (s["r"].value, int(s["c"].value)) for s in found}


def test_golden_records_hold_the_checks_made_at_load() -> None:
    at_load = ("ids-carry-version", "ids-in-declared-set", "key-rows-unique", "rows-complete")
    for case in ("a1", "a2", "a3"):
        found = checks(golden_text(case, "run.jsonld"))
        assert all(found[name] == ("pass", 0) for name in at_load)
    assert checks(golden_text("a3", "run.jsonld"))["left-keys-found-in-right"] == (
        "fail", 152988)


def test_i4_ids_outside_the_release_are_an_error_at_load(study_dir: Path) -> None:
    write_small_quant(study_dir, REAL_V38 + NOT_IN_V38)
    with pytest.raises(ef.UnknownIdError) as raised:
        run_notebook(NOTEBOOK.format(name="i4-unknown-ids"), study_dir)
    assert raised.value.columns == ("tx_id",)
    assert raised.value.count == len(NOT_IN_V38)


def test_i6_ids_without_versions_are_an_error_at_load(study_dir: Path) -> None:
    write_small_quant(study_dir, tuple(t.split(".")[0] for t in REAL_V38))
    with pytest.raises(ef.UnversionedIdError) as raised:
        run_notebook(NOTEBOOK.format(name="i6-unversioned"), study_dir)
    assert raised.value.columns == ("tx_id",)
    assert raised.value.count == len(REAL_V38)


def test_p20_a_repeated_row_is_an_error_at_load(study_dir: Path) -> None:
    quant = real_quant(study_dir)
    pl.concat([quant, quant.head(1)]).write_parquet(study_dir / "made_up_quant.parquet")
    with pytest.raises(ef.DuplicateKeyError) as raised:
        run_notebook(NOTEBOOK.format(name="p20-repeated"), study_dir)
    assert raised.value.columns == ("sample", "tx_id")
    assert raised.value.count == 1


def test_p20_a_missing_row_is_an_error_when_complete_is_claimed(study_dir: Path) -> None:
    real_quant(study_dir).tail(-3).write_parquet(study_dir / "made_up_quant.parquet")
    with pytest.raises(ef.IncompleteTableError) as raised:
        run_notebook(NOTEBOOK.format(name="p20-missing"), study_dir)
    assert raised.value.columns == ("sample", "tx_id")
    assert raised.value.count == 3


def test_i3_stripping_versions_from_an_id_column_is_an_error(study_dir: Path) -> None:
    text = golden_text("a1", "notebook.py")
    at = text.index("gene = (")
    strip = 'quant = quant.with_columns(pl.col("tx_id").str.replace(r"\\.\\d+$", ""))\n'
    with pytest.raises(ef.UndeclaredIdOperationError) as raised:
        run_notebook(text[:at] + strip + text[at:], study_dir)
    assert raised.value.column == "tx_id"


def gtf_line(transcript: str, gene: str) -> str:
    attributes = f'gene_id "{gene}"; transcript_id "{transcript}"; gene_type "lncRNA";'
    return "\t".join(["chr1", "MADEUP", "transcript", "1", "100", ".", "+", ".", attributes])


def write_gtf(path: Path, rows: tuple[tuple[str, str], ...]) -> Path:
    with gzip.open(path, "wt", encoding="utf-8") as out:
        out.write("##description: made-up annotation for a test\n")
        out.writelines(gtf_line(t, g) + "\n" for t, g in rows)
    return path


GOOD_ROWS = (("ENST00000000001.1", "ENSG00000000001.1"),
             ("ENST00000000002.3", "ENSG00000000001.1"),
             ("ENST00000000003.1", "ENSG00000000002.2"))


def test_a_well_formed_source_is_accepted(tmp_path: Path) -> None:
    assert kb.validate_gtf_source(write_gtf(tmp_path / "good.gtf.gz", GOOD_ROWS)) == 3


def test_i5_a_transcript_with_two_genes_is_refused_as_a_trusted_source(tmp_path: Path) -> None:
    rows = GOOD_ROWS + (("ENST00000000003.1", "ENSG00000000009.1"),)
    with pytest.raises(kb.SourceValidationError) as raised:
        kb.validate_gtf_source(write_gtf(tmp_path / "two_genes.gtf.gz", rows))
    assert raised.value.failed == "one-gene-per-transcript"
    assert raised.value.count == 1


def test_a_source_with_unversioned_ids_is_refused(tmp_path: Path) -> None:
    rows = GOOD_ROWS + (("ENST00000000004", "ENSG00000000002.2"),)
    with pytest.raises(kb.SourceValidationError) as raised:
        kb.validate_gtf_source(write_gtf(tmp_path / "unversioned.gtf.gz", rows))
    assert raised.value.failed == "ids-carry-version"
    assert raised.value.count == 1
