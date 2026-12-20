import Study_tx2gene_demo

/-!
# Study `tx2gene-demo`: proof file

Written by: hand. In the prototype this file is written by an LLM and kept
while it still compiles against the generated file.

The goal the generated file names is not provable: the pipeline takes a mean
where the claimed meaning needs a sum. This file proves instead *where* the
output agrees with the claimed meaning, using a theorem from the known-wrong
library. It restates no goal and adds no axioms.
-/

namespace Study.tx2gene_demo

open Epiform

variable (G : Gencode) {Sample : Type}
variable (W : RnaMolecules Sample (G.TxId 38))

/-- Verdict for `urn:epiform:claim:9bbbf8ad550c0b8552190b0541825730bf8f89f0b1c285f308579a6d73c66ca1`: **contingent**.
The output equals gene-level TPM exactly at the (sample, gene) pairs where the
gene has one transcript or its TPM is zero.
Known-wrong theorem: `KnownWrong.mean_txTPM_eq_geneTPM_iff`. -/
theorem claim_characterized (quant : TxQuant W) (gtf : G.Gtf 38) :
    Characterizes (t_group G W quant gtf).dom (t_group G W quant gtf).den
      (W.geneTPM (G.geneOf 38))
      (fun p => Set.ncard {t | G.geneOf 38 t = p.2} = 1
        ∨ W.geneTPM (G.geneOf 38) p = 0) := by
  rintro ⟨s, γ⟩ ⟨⟨_, t⟩, -, hk⟩
  dsimp only [Table.den]
  exact KnownWrong.mean_txTPM_eq_geneTPM_iff W _ (G.geneOf 38) s γ
    (fun _ _ => trivial) ⟨t, (Prod.mk.inj hk).2⟩

end Study.tx2gene_demo
