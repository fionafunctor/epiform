"""Case A1: the good pipeline. Transcript-level TPM to gene-level TPM, by sum."""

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
)

gene.claim(
    ef.DfMeaning(
        kind="GeneQuant",
        release=38,
        roles={"sample": "sample", "gene": "gene_id", "value": "tpm"},
    )
)

run.finish()
