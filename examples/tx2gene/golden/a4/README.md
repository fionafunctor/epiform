# Golden files for case A4 (log1p before the sum)

**Status: proposed (Dec 26, 2026), awaiting the maintainer's review.** Unlike
A1 to A3, these files were not written by hand first: the notebook and the
proof file were, and the record, the generated Lean file and the certificate
are what Epiform's code produced from them. `node_ids.py` re-derives the
record's IDs independently of that code. Tied to Polars 2.2.0.

The notebook is A1's with the `log1p` step moved: A1 takes `log1p` of the
summed values, A4 takes it of the transcript values before the join. The claim
is the same, "log1p of gene-level TPM" (`Log1pGeneQuant`). The two loads have
the same IDs as in A1; everything from the rewrite on differs.

| File | What it is |
| --- | --- |
| `notebook.py` | The user's notebook. |
| `run.jsonld` | The run record. It has one more operation and table than A1's. |
| `lean/Study_tx2gene_demo.lean` | The generated Lean file. It compiles. The goal it names is not provable. |
| `lean/Study_tx2gene_demo_Proof.lean` | Proves where the output does agree with the claimed meaning, by a known-wrong theorem about logarithms. |
| `certificate.json` | Verdict `contingent`, with the condition and the theorem. |
| `node_ids.py` | The node ID scheme in runnable form. |

## Choices made while drafting (for review)

1. **Verdict.** A sum of `log (1 + x)` is the logarithm of a product, so it
   equals `log (1 + the sum)` only when at most one term is nonzero. The proof
   file proves exactly that for the output: `contingent`, with the condition
   `{t | G.geneOf 38 t = p.2 ∧ W.txTPM (p.1, t) ≠ 0}.ncard ≤ 1`.
2. **The step in the record** is `op: "with_columns"` with
   `params: {exprs: [{output, function: "log1p", column}]}`; in Lean it is
   `mapValues (fun v => Real.log (1 + (v : ℝ)))`. The values are real numbers
   from that step on.
3. **The meaning kind** `Log1pGeneQuant` is new in core release v1.
