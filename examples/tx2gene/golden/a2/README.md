# Golden files for case A2 (the mean in place of the sum)

**Status: golden (reviewed and approved by Jane, 2026-12-19).** Written by
hand; no Epiform code produced these files. Change them only with the
maintainer's approval. Tied to Polars 2.2.0.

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
   the output equals gene-level TPM exactly at rows where the gene has one
   transcript or its TPM is zero. It does not say the output is wrong for
   *this* data; Lean never sees the data.
2. **The proof file states a new theorem** (`claim_characterized`) and leaves
   the generated goal unproved. Spec P12 says the proof file proves the named
   goals without changing their statements; a characterization is a second kind of
   content for that file.
3. **Certificate shape:** a `characterization` entry in place of `proved`, with the
   condition as Lean prints it. The condition in words is left out of the demo
   (Dec 19); it will be stored with the known-wrong theorem later.
