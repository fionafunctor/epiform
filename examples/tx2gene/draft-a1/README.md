# Draft golden files for case A1 (the good pipeline)

**Status: draft for review. Not golden yet.** Nothing here is an interface
until the maintainer approves it. Checksums and node IDs are real and can be
re-derived with `node_ids.py`; no Epiform code produced any of these files.

| File | What it is |
| --- | --- |
| `notebook.py` | The user's notebook. |
| `run.jsonld` | The run record the wrappers would write (one named graph). |
| `lean/Study_tx2gene_demo.lean` | The generated Lean file. No proofs. |
| `lean/Study_tx2gene_demo_Proof.lean` | The proof file. |
| `node_ids.py` | Draft aid: the node ID scheme in runnable form. |
| `certificate.json` | The certificate: proved / checked at run time / assumed. |

## Open points (each one changes these files)

1. **Input files and checksums: settled (Dec 18).** The acceptance tests use
   the real GENCODE 38 GTF. The quant file is written by
   `examples/tx2gene/make_quant.py` (fixed seed, 5 samples) into the study's
   data folder, which is not in git. The file checksums here are real. They
   hold for Polars 2.2.0; the golden files are tied to the locked Polars
   version. Node IDs are still placeholders.
2. **Node ID scheme: decided in outline (Dec 18).** An ID is the SHA-256 of a
   canonical JSON object. An operation hashes its name, its reduced
   parameters and its inputs' IDs; Polars' raw tree is left out; a load also
   hashes the meaning attached to its output. A table takes its operation's
   hash. A file is named by its checksum. A run is named by the user, or by a
   random adjective-noun pair. Details chosen here and open to change: the
   full 64-character hash is used; a check hashes the operation it is about,
   its name and its parameters; a claim hashes its table and its meaning.
3. **IRI scheme: accepted.** `urn:epiform:...`.
4. **Run-time checks that Lean does not use.** P2 and P3 pass here but the
   proof does not need them: coverage follows from the GTF's load guarantee.
5. **How much of the Polars expression is recorded.** The group-by step holds
   both a reduced form (`function: sum`) and the raw Polars tree.
6. **One Lean definition per recorded table**, named after the node, against
   one definition for the whole pipeline (as in `lean/Epiform/Demo/`).
7. **`rows_covered` on the certificate** is prose here.
