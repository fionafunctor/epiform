# The tx2gene demo study

Transcript-level TPM to gene-level TPM, with real GENCODE annotation files and
an invented quant table.

## Input files

The inputs live in `data/`, which is not in git. From this folder:

    uv run epiform fetch
    uv run python make_quant.py

`fetch` downloads the two GENCODE files core lists and keeps each only if it
has the published checksum; the server throttles, so it retries. Expected
SHA-256 checksums:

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

## Running the study

See "Running the demo" in the repository's README. The folders:

| Folder | Holds | In git |
| --- | --- | --- |
| `notebooks/` | the three notebooks (the same text as the golden ones) | yes |
| `data/` | input files | no |
| `staging/` | run records, written by the notebooks | no |
| `lean/<run>/` | the generated Lean file (not in git) and the proof file (in git) | partly |
| `certificates/<run>/` | `certificate.json` and `lean_output.txt` | no |
| `.epiform/` | the study's store | no |
