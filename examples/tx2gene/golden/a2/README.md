# Golden files for case A2 (the mean in place of the sum)

**Status: changed on Dec 26, 2026 at the maintainer's request; awaiting her
review.** The earlier version (approved Dec 18 and 19) had gene-level TPM as
its goal. All four cases now share one goal, log1p of gene-level TPM, so this
notebook gained a last step, `with_columns(pl.col("tpm").log1p())`, and claims
`Log1pGeneQuant`. The notebook and the proof file were edited by hand; the
record, the generated Lean file and the certificate are what Epiform's code
produced from them. `node_ids.py` re-derives the record's IDs independently.
Tied to Polars 2.2.0. Change them only with the maintainer's approval.

The notebook is A1's with `.mean()` for `.sum()`. Everything upstream of the
group-by is the same content as in A1, so those nodes have the same IDs as in
A1; the group-by, the claim and the run differ.

| File | What it is |
| --- | --- |
| `notebook.py` | The user's notebook. |
| `run.jsonld` | The run record. |
| `lean/Study_tx2gene_demo.lean` | The generated Lean file. It compiles: the pipeline is well typed. The goal it names is not provable. |
| `lean/Study_tx2gene_demo_Proof.lean` | Proves where the output does agree with the claimed meaning, by a known-wrong theorem. |
| `certificate.json` | Verdict `contingent`, with the condition and the theorem. |
| `node_ids.py` | The node ID scheme in runnable form. |

## Choices made while drafting (accepted with the files)

1. **What `contingent` means here.** The proof file proves a characterization:
   the output equals log1p of gene-level TPM exactly at rows where the gene has one
   transcript or its TPM is zero. It does not say the output is wrong for
   *this* data; Lean never sees the data.
2. **The proof file states a new theorem** (`claim_characterized`) and leaves
   the generated goal unproved. Spec P12 says the proof file proves the named
   goals without changing their statements; a characterization is a second kind of
   content for that file.
3. **Certificate shape:** a `characterization` entry in place of `proved`, with the
   condition as Lean prints it. The condition in words is left out of the demo
   (Dec 19); it will be stored with the known-wrong theorem later.
