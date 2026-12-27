# Golden files for case A1 (the good pipeline)

**Status: changed on Dec 26, 2026 at the maintainer's request; awaiting her
review.** The earlier version (approved Dec 18 and 19) had gene-level TPM as
its goal. All four cases now share one goal, log1p of gene-level TPM, so this
notebook gained a last step, `with_columns(pl.col("tpm").log1p())`, and claims
`Log1pGeneQuant`. The notebook and the proof file were edited by hand; the
record, the generated Lean file and the certificate are what Epiform's code
produced from them. `node_ids.py` re-derives the record's IDs independently.
Tied to Polars 2.2.0. Change them only with the maintainer's approval.

| File | What it is |
| --- | --- |
| `notebook.py` | The user's notebook. |
| `run.jsonld` | The run record the wrappers would write (one named graph). |
| `lean/Study_tx2gene_demo.lean` | The generated Lean file. No proofs. |
| `lean/Study_tx2gene_demo_Proof.lean` | The proof file. |
| `node_ids.py` | The node ID scheme in runnable form. |
| `certificate.json` | The certificate: proved / checked at run time / assumed. |

## How the values were fixed

* Input files: the real GENCODE 38 annotation GTF, and the quant file written
  by `examples/tx2gene/make_quant.py`. Both go in `examples/tx2gene/data/`,
  which is not in git.
* Node IDs: SHA-256 of a canonical JSON object; see `node_ids.py`, which
  re-derives every ID here.
* Run: named by the user, scoped under the study.
* Rows covered: the Lean predicate as Lean prints it after
  `dsimp only [Table.dom]` on the output table's domain.

## Not settled

* An English template for the rows-covered line (after the demo).
* Details of the ID scheme chosen while drafting (full 64-character hashes;
  what a check and a claim hash) are open to change.
