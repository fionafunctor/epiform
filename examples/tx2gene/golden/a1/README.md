# Golden files for case A1 (the good pipeline)

**Status: golden (reviewed and approved by Jane, 2026-12-18).** These files are
the target the wrappers, the generator and the certificate writer must
reproduce. They were written by hand; no Epiform code produced them. They are
tied to Polars 2.2.0. Change them only with the maintainer's approval.

| File | What it is |
| --- | --- |
| `notebook.py` | The user's notebook. |
| `run.jsonld` | The run record the wrappers would write (one named graph). |
| `lean/Study_tx2gene_demo.lean` | The generated Lean file. No proofs. |
| `lean/Study_tx2gene_demo_Proof.lean` | The proof file. |
| `node_ids.py` | Draft aid: the node ID scheme in runnable form. |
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
