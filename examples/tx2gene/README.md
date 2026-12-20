# The tx2gene demo study

Transcript-level TPM to gene-level TPM, with real GENCODE annotation files and
an invented quant table.

## Input files

The inputs live in `data/`, which is not in git. From the repository root:

    mkdir -p examples/tx2gene/data
    cd examples/tx2gene/data
    base=https://ftp.ebi.ac.uk/pub/databases/gencode/Gencode_human
    curl --retry 5 --retry-delay 10 -O $base/release_38/gencode.v38.annotation.gtf.gz
    curl --retry 5 --retry-delay 10 -O $base/release_19/gencode.v19.annotation.gtf.gz
    cd ../../..
    uv run python examples/tx2gene/make_quant.py

The server throttles, hence the retries. Expected SHA-256 checksums:

| File | SHA-256 |
| --- | --- |
| `gencode.v38.annotation.gtf.gz` | `22020df0d3356e965868f4b193e89fa13e838b950a574349f7fcd461ac01c050` |
| `gencode.v19.annotation.gtf.gz` | `9909e8123a40eca090c3f8e501633f7cc65cd6c4adb83b95009745eca3564d70` |
| `quant.parquet` (Polars 2.2.0) | `1f43bc1612aefe75142efb8d9b271c14e237f73d3bae16efe131311e517a9b1f` |

The acceptance tests check these checksums and fail if a file is missing or
different.

## Golden files

`golden/a1`, `golden/a2` and `golden/a3` hold, for each case, the notebook,
the run record, the Lean files and the certificate that Epiform must
reproduce. See each folder's README.
