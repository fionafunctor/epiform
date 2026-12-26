"""Case A4: log1p of the transcript TPMs before the sum, claimed to be log1p of
gene-level TPM. Everything else is as in A1."""

import polars as pl

import epiform as ef

run = ef.start(study="tx2gene-demo", core="v1", name="a4-log1p")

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
    quant.with_columns(pl.col("tpm").log1p())
    .join(tx2gene, left_on="tx_id", right_on="transcript_id", how="left")
    .group_by("sample", "gene_id")
    .agg(pl.col("tpm").sum())
)

gene.claim(
    ef.DfMeaning(
        kind="Log1pGeneQuant",
        release=38,
        roles={"sample": "sample", "gene": "gene_id", "value": "tpm"},
    )
)

run.finish()
