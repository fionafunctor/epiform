import Mathlib

/-!
# Meaning-tagged tables: a first compiled test

A table's *type* records (a) its keys and (b) what each value means.
Lean never sees rows. A `Table` holds only a reference to the real dataframe.

Contents
1. The world the meanings talk about (molecules in samples), never materialized.
2. `Table K den`: a table with keys `K` whose values mean `den`.
3. Operations change the meaning tag mechanically.
4. Theorem: summing transcript TPM over a gene's transcripts *is* gene TPM.
5. The pipeline `txToGene` typechecks only because of that theorem.
6. The mean is rejected: its meaning is provably not gene TPM.
7. ID-system releases: an hg19 map cannot be applied to an hg38 table.
8. Error safety of operations: `log (x + 1)` is bounded, `log x` is not.
-/

namespace Meaning

open Finset

/-! ## 1. The world -/

section World

variable {Sample Tx Gene : Type} [Fintype Tx] [DecidableEq Tx] [DecidableEq Gene]
-- For each sample, an abstract finite set of RNA molecules.
variable (Mol : Sample → Type) [∀ s, Fintype (Mol s)]
-- Which transcript each molecule is a copy of.
variable (txOf : ∀ s, Mol s → Tx)

/-- Parts per million of sample `s`'s molecules that satisfy `P`. -/
def share (s : Sample) (P : Mol s → Prop) [DecidablePred P] : ℚ :=
  10 ^ 6 * (#{m | P m} : ℚ) / (Fintype.card (Mol s) : ℚ)

/-- Meaning of a transcript-level TPM value at key `(s, t)`. -/
def txTPM : Sample × Tx → ℚ :=
  fun p => share Mol p.1 (fun m => txOf p.1 m = p.2)

/-- Meaning of a gene-level TPM value at key `(s, γ)`, given `g : Tx → Gene`. -/
def geneTPM (g : Tx → Gene) : Sample × Gene → ℚ :=
  fun p => share Mol p.1 (fun m => g (txOf p.1 m) = p.2)

end World

/-! ## 2. Tables tagged by their meaning -/

/-- A table with key type `K` whose value at key `k` means `den k`.
It carries no data, only a reference to the real dataframe.
The constructor is private: outside this file, a table can only come from a
trusted source (a tool's stated guarantee) or from the operations below. -/
structure Table (K : Type) (den : K → ℚ) where
  private mk ::
  ref : String

/-- Relabel a table once the two meanings are proved equal. -/
def Table.retag {K : Type} {den den' : K → ℚ} (_h : den = den')
    (t : Table K den) : Table K den' := ⟨t.ref⟩

/-! ## 3. Operations compute the new meaning tag -/

/-- Group by `g` and sum. -/
def sumAlong {S A B : Type} [Fintype A] [DecidableEq B] (g : A → B)
    {den : S × A → ℚ} (t : Table (S × A) den) :
    Table (S × B) (fun p => ∑ a with g a = p.2, den (p.1, a)) := ⟨t.ref⟩

/-- Group by `g` and take the mean. -/
def meanAlong {S A B : Type} [Fintype A] [DecidableEq B] (g : A → B)
    {den : S × A → ℚ} (t : Table (S × A) den) :
    Table (S × B)
      (fun p => (∑ a with g a = p.2, den (p.1, a)) / (#{a | g a = p.2} : ℚ)) :=
  ⟨t.ref⟩

/-! ## 4. The theorem behind "only the sum fits" -/

section Aggregation

variable {Sample Tx Gene : Type} [Fintype Tx] [DecidableEq Tx] [DecidableEq Gene]
variable (Mol : Sample → Type) [∀ s, Fintype (Mol s)]
variable (txOf : ∀ s, Mol s → Tx)

/-- Counting molecules gene by gene equals counting them transcript by
transcript and adding up over the gene's transcripts. -/
theorem card_gene_eq_sum_card_tx (g : Tx → Gene) (s : Sample) (γ : Gene) :
    #{m : Mol s | g (txOf s m) = γ}
      = ∑ t with g t = γ, #{m : Mol s | txOf s m = t} := by
  rw [card_eq_sum_card_fiberwise (f := txOf s) (t := {t | g t = γ})]
  · refine sum_congr rfl fun t ht => ?_
    congr 1
    ext m
    simp only [mem_filter, mem_univ, true_and] at ht ⊢
    constructor
    · exact fun h => h.2
    · exact fun h => ⟨by rw [h]; exact ht, h⟩
  · intro m hm
    simpa using hm

/-- Summing transcript TPM over a gene's transcripts gives gene TPM. -/
theorem sum_txTPM_eq_geneTPM (g : Tx → Gene) (s : Sample) (γ : Gene) :
    ∑ t with g t = γ, txTPM Mol txOf (s, t) = geneTPM Mol txOf g (s, γ) := by
  simp only [txTPM, geneTPM, share]
  rw [card_gene_eq_sum_card_tx Mol txOf g s γ, Nat.cast_sum, mul_sum, sum_div]

/-! ## 5. The pipeline: typechecks only because of the theorem -/

/-- Transcript-level TPM table to gene-level TPM table. -/
def txToGene (g : Tx → Gene) (t : Table (Sample × Tx) (txTPM Mol txOf)) :
    Table (Sample × Gene) (geneTPM Mol txOf g) :=
  (sumAlong g t).retag
    (funext fun p => sum_txTPM_eq_geneTPM Mol txOf g p.1 p.2)

end Aggregation

/-! ## 6. The mean is rejected

A tiny world: one sample, two molecules, two transcripts (one molecule each),
one gene. Each transcript has TPM 500000, the gene has TPM 1000000.
The mean gives 500000. -/

section MeanFails

/-- one sample, molecules = `Bool`, transcripts = `Bool`, one gene -/
abbrev toyMol : Unit → Type := fun _ => Bool
abbrev toyTxOf : ∀ s, toyMol s → Bool := fun _ m => m
abbrev toyGene : Bool → Unit := fun _ => ()

/-- The meaning that `meanAlong` produces is NOT gene TPM. -/
theorem mean_meaning_ne_geneTPM :
    (fun p : Unit × Unit =>
        (∑ a with toyGene a = p.2, txTPM toyMol toyTxOf (p.1, a))
          / (#{a | toyGene a = p.2} : ℚ))
      ≠ geneTPM toyMol toyTxOf toyGene := by
  intro h
  have h' := congrFun h ((), ())
  have c1 : #({m ∈ ({true, false} : Finset Bool) | toyTxOf () m = true}) = 1 := by decide
  have c2 : #({m ∈ ({true, false} : Finset Bool) | toyTxOf () m = false}) = 1 := by decide
  simp [txTPM, geneTPM, share] at h'
  rw [c1, c2] at h'
  norm_num at h'

/-- The sum, in the same toy world, does give gene TPM (instance of §4). -/
example :
    (fun p : Unit × Unit => ∑ a with toyGene a = p.2, txTPM toyMol toyTxOf (p.1, a))
      = geneTPM toyMol toyTxOf toyGene :=
  funext fun p => sum_txTPM_eq_geneTPM toyMol toyTxOf toyGene p.1 p.2

end MeanFails

/-! ## 7. ID-system releases are part of the key type -/

section Releases

inductive Release
  | hg19
  | hg38

variable {Sample Gene : Type} [DecidableEq Gene]
-- Transcript IDs, one type per release.
variable (TxId : Release → Type) [∀ r, Fintype (TxId r)]
variable {den : Sample × TxId .hg38 → ℚ}

/-- An hg38 table with an hg38 map: accepted. -/
example (tbl : Table (Sample × TxId .hg38) den) (g38 : TxId .hg38 → Gene) :=
  sumAlong g38 tbl

/- An hg38 table with an hg19 map: rejected by the type checker.
`#check_failure` succeeds only if the expression fails to typecheck. -/
#check_failure fun (tbl : Table (Sample × TxId .hg38) den)
    (g19 : TxId .hg19 → Gene) => sumAlong g19 tbl

end Releases

/-! ## 8. Error safety is a property of the operation -/

section ErrorSafety

/-- `log (x + 1)` on `x ≥ 0`: the output moves no more than the input. -/
theorem log_add_one_safe (x y : ℝ) (hx : 0 ≤ x) (hxy : x ≤ y) :
    Real.log (y + 1) - Real.log (x + 1) ≤ y - x := by
  have hx1 : 0 < x + 1 := by linarith
  have hy1 : 0 < y + 1 := by linarith
  rw [← Real.log_div hy1.ne' hx1.ne']
  have h1 : Real.log ((y + 1) / (x + 1)) ≤ (y + 1) / (x + 1) - 1 :=
    Real.log_le_sub_one_of_pos (div_pos hy1 hx1)
  have h2 : (y + 1) / (x + 1) - 1 = (y - x) / (x + 1) := by
    field_simp
    ring
  have h3 : (y - x) / (x + 1) ≤ y - x :=
    div_le_self (by linarith) (by linarith)
  linarith

/-- Plain `log` on `(0, 1]`: no bound `K` works. For every `K` there is an
input `x` whose log moves more than `K` times the distance from `x` to `1`. -/
theorem log_not_safe (K : ℝ) (hK : 0 ≤ K) :
    ∃ x : ℝ, 0 < x ∧ x ≤ 1 ∧ K * |x - 1| < |Real.log x - Real.log 1| := by
  refine ⟨Real.exp (-(K + 1)), Real.exp_pos _, ?_, ?_⟩
  · exact Real.exp_le_one_iff.mpr (by linarith)
  · have hpos : 0 < Real.exp (-(K + 1)) := Real.exp_pos _
    have hle : Real.exp (-(K + 1)) ≤ 1 := Real.exp_le_one_iff.mpr (by linarith)
    have habs : |Real.exp (-(K + 1)) - 1| ≤ 1 := by
      rw [abs_le]
      constructor <;> linarith
    have hlog : |Real.log (Real.exp (-(K + 1))) - Real.log 1| = K + 1 := by
      rw [Real.log_exp, Real.log_one, sub_zero, abs_neg, abs_of_pos (by linarith)]
    rw [hlog]
    have := mul_le_mul_of_nonneg_left habs hK
    linarith

end ErrorSafety

end Meaning

/-! ## Which axioms do the results rest on? -/
#print axioms Meaning.txToGene
#print axioms Meaning.mean_meaning_ne_geneTPM
#print axioms Meaning.log_add_one_safe
#print axioms Meaning.log_not_safe
