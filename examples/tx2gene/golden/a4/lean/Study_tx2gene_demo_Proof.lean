import Study_tx2gene_demo

/-!
# Study `tx2gene-demo`: proof file

Written by: Claude (an LLM), in conversation with the maintainer, who reviewed
it. It was written beforehand, against the generated file; no Epiform command
writes or changes it. It is kept while it still compiles against that file.

The goal the generated file names is not provable: the pipeline adds up
`log (1 + TPM)` over a gene's transcripts, and the claimed meaning is
`log (1 + the gene's TPM)`. A sum of logarithms is the logarithm of a product,
not of a sum. This file proves instead *where* the output agrees with the
claimed meaning, using a theorem from the known-wrong library. It restates no
goal and adds no axioms.
-/

namespace Study.tx2gene_demo

open Epiform

variable (G : Gencode) {Sample : Type}
variable (W : RnaMolecules Sample (G.TxId 38))

/-- Verdict for `urn:epiform:claim:86bacb62fae75b828410cf0345cd502724b18a7ee91247e218c90961615bf31c`: **contingent**.
The output equals `log (1 + gene-level TPM)` exactly at the (sample, gene)
pairs where at most one transcript of the gene has a nonzero TPM.
Known-wrong theorem: `KnownWrong.sum_log1p_txTPM_eq_log1p_geneTPM_iff`. -/
theorem claim_characterized (quant : TxQuant W) (gtf : G.Gtf 38) :
    Characterizes (t_group G W quant gtf).dom (t_group G W quant gtf).den
      (fun p => Real.log (1 + (W.geneTPM (G.geneOf 38) p : ℝ)))
      (fun p => Set.ncard {t | G.geneOf 38 t = p.2 ∧ W.txTPM (p.1, t) ≠ 0} ≤ 1) := by
  rintro ⟨s, γ⟩ -
  dsimp only [Table.den]
  exact KnownWrong.sum_log1p_txTPM_eq_log1p_geneTPM_iff W _ (G.geneOf 38) s γ
    fun _ _ => trivial

end Study.tx2gene_demo
