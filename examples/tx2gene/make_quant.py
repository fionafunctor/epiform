"""Write the demo's synthetic transcript-level TPM table.

Usage (from the repository root):

    uv run python examples/tx2gene/make_quant.py

Reads ``examples/tx2gene/data/gencode.v38.annotation.gtf.gz`` and writes
``examples/tx2gene/data/quant.parquet``: one row for every (sample, GENCODE 38
transcript) pair, columns ``sample``, ``tx_id``, ``tpm``.

The values are invented. They are not measurements of anything. Within each
sample they add up to one million, as TPM does, up to float rounding.

The output is deterministic: a fixed seed, integer draws only (so no platform's
maths library is involved), one correctly rounded division per value, and
explicit parquet settings. The file's bytes are expected to be the same on any
machine *for the same Polars version*; the golden files are tied to that
version.
"""

import gzip
import hashlib
import random
from pathlib import Path

import polars as pl

HERE = Path(__file__).parent
GTF = HERE / "data" / "gencode.v38.annotation.gtf.gz"
OUT = HERE / "data" / "quant.parquet"

SEED = 20261218
N_SAMPLES = 5
EXPRESSED_PERCENT = 40
MAX_WEIGHT = 1000


def transcript_ids(gtf: Path) -> tuple[str, ...]:
    """Transcript IDs of the GTF's transcript rows, in file order."""
    marker = 'transcript_id "'
    ids: list[str] = []
    with gzip.open(gtf, "rt", encoding="utf-8") as lines:
        for line in lines:
            if line.startswith("#"):
                continue
            fields = line.split("\t")
            if fields[2] != "transcript":
                continue
            start = fields[8].index(marker) + len(marker)
            ids.append(fields[8][start : fields[8].index('"', start)])
    return tuple(ids)


def sample_tpm(rng: random.Random, n: int) -> tuple[float, ...]:
    """Invented TPM values for one sample: integer weights scaled to 1e6."""
    weights = tuple(
        rng.randrange(1, MAX_WEIGHT + 1)
        if rng.randrange(100) < EXPRESSED_PERCENT
        else 0
        for _ in range(n)
    )
    total = sum(weights)
    return tuple(w * 1_000_000 / total for w in weights)


def quant_table(ids: tuple[str, ...]) -> pl.DataFrame:
    rng = random.Random(SEED)
    samples = tuple(f"S{i:02d}" for i in range(1, N_SAMPLES + 1))
    return pl.DataFrame(
        {
            "sample": [s for s in samples for _ in ids],
            "tx_id": [t for _ in samples for t in ids],
            "tpm": [v for _ in samples for v in sample_tpm(rng, len(ids))],
        },
        schema={"sample": pl.String, "tx_id": pl.String, "tpm": pl.Float64},
    )


def main() -> None:
    table = quant_table(transcript_ids(GTF))
    table.write_parquet(
        OUT, compression="zstd", compression_level=3, statistics=False
    )
    digest = hashlib.sha256(OUT.read_bytes()).hexdigest()
    print(f"polars {pl.__version__}")
    print(f"{table.height} rows, {OUT.stat().st_size} bytes")
    print(f"sha256 {digest}")


if __name__ == "__main__":
    main()
