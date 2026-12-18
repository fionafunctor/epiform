import Study_tx2gene_demo

/-!
# Study `tx2gene-demo`: proof file

Written by: hand (draft). In the prototype this file is written by an LLM and
kept while it still compiles against the generated file.

It may not restate or change a goal; it proves the goals the generated file
names, and adds no axioms.
-/

namespace Study.tx2gene_demo

open Epiform

variable (G : Gencode) {Sample : Type}
variable (W : RnaMolecules Sample (G.TxId 38))

/-- Verdict for `urn:epiform:claim:1ec980e6dea143b5c40e74a821a3efcef94ed61500519ae2cf94881b87682f12`: **certified**.
Closing theorem: `RnaMolecules.groupSum_txTPM_eq_geneTPM`. -/
theorem goal_claim (quant : TxQuant W) (gtf : G.Gtf 38) :
    Goal_claim G W quant gtf := by
  rintro ⟨s, γ⟩ -
  dsimp only [Table.den]
  exact W.groupSum_txTPM_eq_geneTPM _ (G.geneOf 38) s γ fun _ _ => trivial

end Study.tx2gene_demo
