# Draft golden files for case A1 (the good pipeline)

**Status: draft for review. Not golden yet.** Nothing here is an interface
until the maintainer approves it. Every `DRAFT-...` token stands for a value
(a checksum or a node ID) that cannot be fixed until the open points below are
settled.

| File | What it is |
| --- | --- |
| `notebook.py` | The user's notebook. |
| `run.jsonld` | The run record the wrappers would write (one named graph). |
| `lean/Study_tx2gene_demo.lean` | The generated Lean file. No proofs. |
| `lean/Study_tx2gene_demo_Proof.lean` | The proof file. |
| `certificate.json` | The certificate: proved / checked at run time / assumed. |

## Open points (each one changes these files)

1. **Input files and checksums.** Node IDs are meant to be content-addressed,
   so they depend on the input files' checksums. The quant file is synthetic
   and does not exist yet. The full GENCODE GTF is known by checksum (phase 0),
   but tests on it need a 46 MB download from a server that throttles.
2. **Node ID scheme.** What exactly is hashed to name an operation and a table.
3. **IRI scheme.** `urn:epiform:...` is used here.
4. **Run-time checks that Lean does not use.** P2 and P3 pass here but the
   proof does not need them: coverage follows from the GTF's load guarantee.
5. **How much of the Polars expression is recorded.** The group-by step holds
   both a reduced form (`function: sum`) and the raw Polars tree.
6. **One Lean definition per recorded table**, named after the node, against
   one definition for the whole pipeline (as in `lean/Epiform/Demo/`).
7. **`rows_covered` on the certificate** is prose here.
