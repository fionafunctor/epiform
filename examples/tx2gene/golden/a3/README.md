# Golden files for case A3 (annotation from GENCODE 19, quant from GENCODE 38)

**Status: golden (reviewed and approved by Jane, 2026-12-19).** Written by
hand; no Epiform code produced these files. Change them only with the
maintainer's approval. Tied to Polars 2.2.0 and, for `lean_output.txt`, to the
pinned Lean toolchain.

The notebook is A1's with the release 19 GTF.

| File | What it is |
| --- | --- |
| `notebook.py` | The user's notebook. |
| `run.jsonld` | The run record. The run finishes: Polars performs the join. |
| `lean/Study_tx2gene_demo.lean` | The generated Lean file. It does **not** compile, by design: the join is ill typed. |
| `lean_output.txt` | What Lean prints for that file. |
| `certificate.json` | Verdict `failed`, at the join, naming both releases. |
| `node_ids.py` | The node ID scheme in runnable form. |

There is no proof file: there is no well-typed goal to prove.

## What a test should assert about `lean_output.txt`

The wording of Lean's messages changes between toolchains. A test should
assert that the first error is in `t_join` and names both `G.TxId 19` and
`G.TxId 38`, not that the text matches byte for byte. The errors after the
first are consequences of it.

## Choices made while drafting (accepted with the files)

1. **The run is recorded in full and finishes.** The mismatch is found by
   Lean, as spec P1 and case I1 say, not by the wrappers at the join call.
2. **The coverage check (P3) fails as well**, with 152,988 of the 237,012
   distinct transcript IDs not found in release 19. (Counted on the real
   files.) By the Dec 13 decision that alone leaves the output uncertified.
   The certificate shows both findings.
3. **The certificate's `failure` entry** names the step, both columns, both
   Lean types and both releases. The releases are read from the two tables'
   meanings in the record, not parsed out of Lean's message.
4. **The functional check (P2) passes** for release 19 (196,520 transcript
   rows, all distinct; counted on the real file).
