"""Case A2: the mean in place of the sum. Everything else is as in A1."""

import polars as pl

import epiform as ef

run = ef.start(study="tx2gene-demo", core="v1", name="a2-mean")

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
    .agg(pl.col("tpm").mean())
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
