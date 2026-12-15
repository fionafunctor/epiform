import Meaning.Basic

/-!
# Spike: the real pipeline shape

GTF (release r) ──filter to transcripts──▶ tx2gene ─┐
                                                    ├─ lookup join ─ group-by gene, sum ─▶ gene TPM
Salmon quant (release r) ───────────────────────────┘

What this file tests
1. The release reaches tx2gene by *derivation* from the GTF, not by a label.
2. The pipeline is a join followed by a group-by on a value column.
3. The pipeline is accepted because of one theorem (from `Basic.lean`).
4. Bad twin "mean": a theorem says exactly when the mean would be right.
5. Bad twin "release mismatch": the join is rejected.
-/

namespace Meaning.Spike

open Finset

inductive Release
  | v19
  | v38

/-! ## Tables tagged by meaning (values of any type) -/

/-- A table with keys `K`, values of type `V`, whose value at key `k` means `den k`. -/
structure Table (K V : Type) (den : K → V) where
  private mk ::
  ref : String

/-- Relabel once two meanings are proved equal. -/
def Table.retag {K V : Type} {den den' : K → V} (_h : den = den')
    (t : Table K V den) : Table K V den' := ⟨t.ref⟩

/-- A table whose value type depends on the key (needed for the raw GTF). -/
structure DTable (K : Type) (V : K → Type) (den : (k : K) → V k) where
  private mk ::
  ref : String

/-! ## The GTF: an inductive key and key-dependent attributes -/

section GTF

variable (TxId GeneId Exon : Release → Type)

/-- The key of a GTF row: one of three kinds of feature. -/
inductive Feature (r : Release) where
  | gene (g : GeneId r)
  | transcript (t : TxId r)
  | exon (t : TxId r) (e : Exon r)

/-- What a row carries depends on the kind of feature. -/
def Attrs (r : Release) : Feature TxId GeneId Exon r → Type
  | .gene _ => Unit
  | .transcript _ => GeneId r
  | .exon _ _ => GeneId r × Nat

/-- Filter to `feature == "transcript"` and keep the gene attribute. -/
def onlyTranscripts {r : Release}
    {den : (f : Feature TxId GeneId Exon r) → Attrs TxId GeneId Exon r f}
    (t : DTable (Feature TxId GeneId Exon r) (Attrs TxId GeneId Exon r) den) :
    Table (TxId r) (GeneId r) (fun tx => den (.transcript tx)) :=
  ⟨t.ref⟩

end GTF

/-! ## Generic operations: each computes the new meaning -/

/-- Many-to-one lookup join on the second key component.
Both tables must use the *same* key type `A`. -/
def lookupJoin {S A V B : Type} {den : S × A → V} {g : A → B}
    (t : Table (S × A) V den) (_m : Table A B g) :
    Table (S × A) (V × B) (fun p => (den p, g p.2)) :=
  ⟨t.ref⟩

/-- Group by the looked-up value column and sum the numeric column. -/
def groupSum {S A B : Type} [Fintype A] [DecidableEq B] {den : S × A → ℚ × B}
    (t : Table (S × A) (ℚ × B) den) :
    Table (S × B) ℚ
      (fun p => ∑ a with (den (p.1, a)).2 = p.2, (den (p.1, a)).1) :=
  ⟨t.ref⟩

/-- Group by the looked-up value column and average the numeric column. -/
def groupMean {S A B : Type} [Fintype A] [DecidableEq B] {den : S × A → ℚ × B}
    (t : Table (S × A) (ℚ × B) den) :
    Table (S × B) ℚ
      (fun p => (∑ a with (den (p.1, a)).2 = p.2, (den (p.1, a)).1)
        / (#{a | (den (p.1, a)).2 = p.2} : ℚ)) :=
  ⟨t.ref⟩

/-! ## The world, per release -/

section World

variable {Sample : Type} (TxId GeneId Exon : Release → Type)
variable [∀ r, Fintype (TxId r)] [∀ r, DecidableEq (TxId r)] [∀ r, DecidableEq (GeneId r)]
-- Molecules in each sample.
variable (Mol : Sample → Type) [∀ s, Fintype (Mol s)]
-- Which transcript a molecule is a copy of, *as release r defines transcripts*.
variable (txOf : ∀ (r : Release) (s : Sample), Mol s → TxId r)
-- What release r asserts about each feature. The GTF is its authoritative record.
variable (annot : ∀ r, (f : Feature TxId GeneId Exon r) → Attrs TxId GeneId Exon r f)

/-- The transcript-to-gene map of release `r`, defined from the annotation. -/
def geneOf (r : Release) : TxId r → GeneId r :=
  fun tx => annot r (.transcript tx)

/-! ## The good pipeline -/

/-- GTF and quantifications of the same release in, gene-level TPM out.
The release of `tx2gene` is never declared: it comes from the GTF. -/
def pipeline {r : Release}
    (quant : Table (Sample × TxId r) ℚ (txTPM Mol (txOf r)))
    (gtf : DTable (Feature TxId GeneId Exon r) (Attrs TxId GeneId Exon r) (annot r)) :
    Table (Sample × GeneId r) ℚ
      (geneTPM Mol (txOf r) (geneOf TxId GeneId Exon annot r)) :=
  let tx2gene := onlyTranscripts TxId GeneId Exon gtf
  (groupSum (lookupJoin quant tx2gene)).retag
    (funext fun p =>
      sum_txTPM_eq_geneTPM Mol (txOf r) (geneOf TxId GeneId Exon annot r) p.1 p.2)

/-! ## Bad twin 1: the mean -/

/-- The mean of a gene's transcript TPMs equals the gene's TPM exactly when the
gene has a single transcript or its TPM is zero. -/
theorem mean_correct_iff {r : Release} (s : Sample) (γ : GeneId r)
    (hn : 0 < #{t : TxId r | geneOf TxId GeneId Exon annot r t = γ}) :
    (∑ t with geneOf TxId GeneId Exon annot r t = γ, txTPM Mol (txOf r) (s, t))
        / (#{t : TxId r | geneOf TxId GeneId Exon annot r t = γ} : ℚ)
      = geneTPM Mol (txOf r) (geneOf TxId GeneId Exon annot r) (s, γ)
    ↔ (#{t : TxId r | geneOf TxId GeneId Exon annot r t = γ} = 1
        ∨ geneTPM Mol (txOf r) (geneOf TxId GeneId Exon annot r) (s, γ) = 0) := by
  rw [sum_txTPM_eq_geneTPM]
  generalize geneTPM Mol (txOf r) (geneOf TxId GeneId Exon annot r) (s, γ) = x
  generalize #{t : TxId r | geneOf TxId GeneId Exon annot r t = γ} = n at hn ⊢
  have hn' : (n : ℚ) ≠ 0 := by exact_mod_cast hn.ne'
  rw [div_eq_iff hn']
  constructor
  · intro h
    have h0 : x * ((n : ℚ) - 1) = 0 := by linarith
    rcases mul_eq_zero.mp h0 with hx | hn1
    · exact Or.inr hx
    · left
      have : (n : ℚ) = 1 := by linarith
      exact_mod_cast this
  · rintro (h | h)
    · simp [h]
    · simp [h]

/-! ## Bad twin 2: release mismatch -/

-- Quantifications against release 38, GTF of release 19: the join is rejected.
#check_failure fun
    (quant : Table (Sample × TxId .v38) ℚ (txTPM Mol (txOf .v38)))
    (gtf19 : DTable (Feature TxId GeneId Exon .v19) (Attrs TxId GeneId Exon .v19)
      (annot .v19)) =>
  lookupJoin quant (onlyTranscripts TxId GeneId Exon gtf19)

end World

end Meaning.Spike

#print axioms Meaning.Spike.pipeline
#print axioms Meaning.Spike.mean_correct_iff
