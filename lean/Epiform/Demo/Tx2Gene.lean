import Epiform.Core.Rna
import Epiform.Core.Gencode
import Epiform.Core.KnownWrong

/-!
# Demo: transcript TPM to gene TPM (spec cases A1, A2, A3, A5)

Written by hand, in the shape the generator is meant to produce:
* a pipeline *definition* whose type Lean works out (no proofs),
* a *goal statement* (what the study claims the output means),
* and, separately, the proof of that goal (what the proof file will hold).

Throughout: `G` is GENCODE, `W` the molecules in the study's samples, with
transcripts as release 38 defines them. `quant` and `gtf` are the two loaded
files; their types are the load guarantees.
-/

namespace Epiform.Demo

noncomputable section

variable (G : Gencode) {Sample : Type}
variable (W : Molecules Sample (G.TxId 38))

/-! ## A1: the good pipeline -/

/-- GTF 38 → transcript rows; quant 38 joined to them on the transcript ID;
grouped by (sample, gene); TPM summed. -/
def a1 (quant : TxQuant W) (gtf : G.Gtf 38) :=
  (quant.lookupJoin Prod.snd gtf.transcripts).groupSum (fun k v => (k.1, v.2)) Prod.fst

/-- Goal: the output's values are gene-level TPM under release 38's gene map. -/
def A1Goal (quant : TxQuant W) (gtf : G.Gtf 38) : Prop :=
  Agrees (a1 G W quant gtf).dom (a1 G W quant gtf).den (W.geneTPM (G.geneOf 38))

/-- **A1 is certified.** -/
theorem a1_goal (quant : TxQuant W) (gtf : G.Gtf 38) : A1Goal G W quant gtf := by
  rintro ⟨s, γ⟩ -
  dsimp only [Table.den]
  exact W.groupSum_txTPM_eq_geneTPM _ (G.geneOf 38) s γ fun _ _ => ⟨trivial, trivial⟩

/-- The certified output: a table whose type says "gene-level TPM". -/
def a1Certified (quant : TxQuant W) (gtf : G.Gtf 38) :=
  (a1 G W quant gtf).certify (a1_goal G W quant gtf)

/-! ## A2: the mean in place of the sum -/

/-- As A1, with the mean. -/
def a2 (quant : TxQuant W) (gtf : G.Gtf 38) :=
  (quant.lookupJoin Prod.snd gtf.transcripts).groupMean (fun k v => (k.1, v.2)) Prod.fst

/-- **A2 is refuted, with a reason.** The mean pipeline's output equals
gene-level TPM exactly at the (sample, gene) pairs where the gene has one
transcript or its TPM is zero. -/
theorem a2_refuted (quant : TxQuant W) (gtf : G.Gtf 38) :
    Characterizes (a2 G W quant gtf).dom (a2 G W quant gtf).den (W.geneTPM (G.geneOf 38))
      (fun p => Set.ncard {t | G.geneOf 38 t = p.2} = 1
        ∨ W.geneTPM (G.geneOf 38) p = 0) := by
  rintro ⟨s, γ⟩ ⟨⟨_, t⟩, -, hk⟩
  dsimp only [Table.den]
  exact KnownWrong.mean_txTPM_eq_geneTPM_iff W _ (G.geneOf 38) s γ
    (fun _ _ => ⟨trivial, trivial⟩) ⟨t, (Prod.mk.inj hk).2⟩

/-! ## A5: keep only genes with some property, then sum -/

/-- As A1, keeping only rows whose gene satisfies `keep` (for example
"is protein-coding") before grouping. -/
def a5 (keep : G.GeneId 38 → Prop) (quant : TxQuant W) (gtf : G.Gtf 38) :=
  ((quant.lookupJoin Prod.snd gtf.transcripts).filter fun _ v => keep v.2).groupSum
    (fun k v => (k.1, v.2)) Prod.fst

/-- **A5 is certified for the genes that remain.** A filter on a property of
the gene removes whole genes, never part of one. -/
theorem a5_goal (keep : G.GeneId 38 → Prop) (quant : TxQuant W) (gtf : G.Gtf 38) :
    Agrees (a5 G W keep quant gtf).dom (a5 G W keep quant gtf).den
      (W.geneTPM (G.geneOf 38)) := by
  rintro ⟨s, γ⟩ ⟨⟨_, t⟩, ⟨-, hkeep⟩, hk⟩
  obtain ⟨-, rfl⟩ := Prod.mk.inj hk
  dsimp only [Table.den]
  exact W.groupSum_txTPM_eq_geneTPM _ (G.geneOf 38) s _
    fun t' ht' => ⟨⟨trivial, trivial⟩, by simpa [ht'] using hkeep⟩

end

/-! ## A3: release mismatch

Quantifications against release 38, GTF of release 19. The join does not
type-check, and the error names both releases. -/

/--
error: Application type mismatch: The argument
  gtf19.transcripts
has type
  Table (G.TxId 19) (G.GeneId 19) (fun x ↦ True) (G.geneOf 19)
but is expected to have type
  Table (G.TxId 38) (?m.20 G W quant gtf19) (?m.21 G W quant gtf19) (?m.22 G W quant gtf19)
in the application
  Table.lookupJoin quant Prod.snd gtf19.transcripts
-/
#guard_msgs in
example (G : Gencode) {Sample : Type} (W : Molecules Sample (G.TxId 38))
    (quant : TxQuant W) (gtf19 : G.Gtf 19) :=
  quant.lookupJoin Prod.snd gtf19.transcripts

end Epiform.Demo
