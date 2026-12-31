import Study_tx2gene_demo

/-!
# Study `tx2gene-demo`: proof file

Written by: Claude (an LLM), in conversation with the maintainer, who reviewed
it. It was written beforehand, against the generated file; no Epiform command
writes or changes it. It is kept while it still compiles against that file.

The goal the generated file names is not provable: the pipeline takes a mean
where the claimed meaning needs a sum. This file proves instead *where* the
output agrees with the claimed meaning, using a theorem from the known-wrong
library. It restates no goal and adds no axioms.
-/

namespace Study.tx2gene_demo

open Epiform

variable (G : Gencode) {Sample : Type}
variable (W : RnaMolecules Sample (G.TxId 38))

/-- Verdict for `urn:epiform:claim:0651a76cc90e8543b0f6a479eb9c099cb05a542f8c57a7933c20a262da5f8912`: **contingent**.
The output equals `log (1 + gene-level TPM)` exactly at the (sample, gene)
pairs where the gene has one transcript or its TPM is zero.
Known-wrong theorem: `KnownWrong.log1p_mean_txTPM_eq_log1p_geneTPM_iff`. -/
theorem claim_characterized (quant : TxQuant W) (gtf : G.Gtf 38) :
    Characterizes (t_with_columns G W quant gtf).dom (t_with_columns G W quant gtf).den
      (fun p => Real.log (1 + (W.geneTPM (G.geneOf 38) p : ℝ)))
      (fun p => Set.ncard {t | G.geneOf 38 t = p.2} = 1
        ∨ W.geneTPM (G.geneOf 38) p = 0) := by
  rintro ⟨s, γ⟩ ⟨⟨_, t⟩, -, hk⟩
  dsimp only [Table.den]
  exact KnownWrong.log1p_mean_txTPM_eq_log1p_geneTPM_iff W _ (G.geneOf 38) s γ
    (fun _ _ => trivial) ⟨t, (Prod.mk.inj hk).2⟩

end Study.tx2gene_demo
