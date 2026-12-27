"""Case A1: the good pipeline. Transcript-level TPM summed to gene level, then
log1p: the result is log1p of gene-level TPM."""

import polars as pl

import epiform as ef

run = ef.start(study="tx2gene-demo", core="v1", name="a1-good")

tx2gene = run.load_gtf(
    "data/gencode.v38.annotation.gtf.gz",
    features=["transcript"],
    keep_cols=["transcript_id", "gene_id"],
)

quant = run.load_parquet(
    "data/quant.parquet",
    meaning=ef.DfMeaning(
        kind="TxQuant",
        release=38,
        roles={"sample": "sample", "transcript": "tx_id", "value": "tpm"},
        complete=True,
    ),
)

gene = (
    quant.join(tx2gene, left_on="tx_id", right_on="transcript_id", how="left")
    .group_by("sample", "gene_id")
    .agg(pl.col("tpm").sum())
    .with_columns(pl.col("tpm").log1p())
)

gene.claim(
    ef.DfMeaning(
        kind="Log1pGeneQuant",
        release=38,
        roles={"sample": "sample", "gene": "gene_id", "value": "tpm"},
    )
)

run.finish()
