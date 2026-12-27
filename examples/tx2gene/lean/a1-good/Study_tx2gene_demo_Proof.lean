import Study_tx2gene_demo

/-!
# Study `tx2gene-demo`: proof file

Written by: Claude (an LLM), in conversation with the maintainer, who reviewed
it. It was written beforehand, against the generated file; no Epiform command
writes or changes it. It is kept while it still compiles against that file.

It may not restate or change a goal; it proves the goals the generated file
names, and adds no axioms.
-/

namespace Study.tx2gene_demo

open Epiform

variable (G : Gencode) {Sample : Type}
variable (W : RnaMolecules Sample (G.TxId 38))

/-- Verdict for `urn:epiform:claim:cd50cc626e41e144066d404d10be8264d0d9a1544f738f1ff4861eb48519a232`: **certified**.
The summed values are gene-level TPM by `RnaMolecules.groupSum_txTPM_eq_geneTPM`;
`log (1 + ·)` is then applied to both sides. -/
theorem goal_claim (quant : TxQuant W) (gtf : G.Gtf 38) :
    Goal_claim G W quant gtf := by
  rintro ⟨s, γ⟩ -
  dsimp only [Table.den]
  rw [W.groupSum_txTPM_eq_geneTPM _ (G.geneOf 38) s γ fun _ _ => trivial]

end Study.tx2gene_demo
