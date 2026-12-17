import Epiform.Core.Table
import Epiform.Core.Sums

/-!
# RNA abundance: what a TPM value stands for

The meanings here talk about the RNA molecules in each sample. The molecules
are never listed or counted by anyone: they are what the numbers are *about*.

* `txTPM (s, t)`: of the molecules in sample `s`, how many per million are
  copies of transcript `t`.
* `geneTPM g (s, γ)`: of the molecules in sample `s`, how many per million are
  copies of a transcript that `g` assigns to gene `γ`.

Main result: adding up `txTPM` over the transcripts of a gene gives `geneTPM`.
-/

namespace Epiform

open Finset
open scoped Classical

noncomputable section

/-- The RNA molecules in each sample, and which transcript each one is a copy of. -/
structure Molecules (Sample Tx : Type) where
  /-- The molecules in sample `s`. -/
  Mol : Sample → Type
  /-- Each sample has finitely many. -/
  [finMol : ∀ s, Fintype (Mol s)]
  /-- The transcript a molecule is a copy of. -/
  txOf : ∀ s, Mol s → Tx

attribute [instance] Molecules.finMol

namespace Molecules

variable {Sample Tx Gene : Type} (W : Molecules Sample Tx)

/-- Parts per million of sample `s`'s molecules that satisfy `P`. -/
def partsPerMillion (s : Sample) (P : W.Mol s → Prop) : ℚ :=
  10 ^ 6 * (#{m | P m} : ℚ) / (Fintype.card (W.Mol s) : ℚ)

/-- What a transcript-level TPM value at key `(s, t)` stands for. -/
def txTPM : Sample × Tx → ℚ :=
  fun p => W.partsPerMillion p.1 (fun m => W.txOf p.1 m = p.2)

/-- What a gene-level TPM value at key `(s, γ)` stands for, given the
transcript-to-gene map `g`. -/
def geneTPM (g : Tx → Gene) : Sample × Gene → ℚ :=
  fun p => W.partsPerMillion p.1 (fun m => g (W.txOf p.1 m) = p.2)

variable [Fintype Tx]

/-- Counting a gene's molecules equals counting them transcript by transcript
and adding up over the gene's transcripts. -/
theorem card_gene_eq_sum_card_tx (g : Tx → Gene) (s : Sample) (γ : Gene) :
    #{m : W.Mol s | g (W.txOf s m) = γ}
      = ∑ t with g t = γ, #{m : W.Mol s | W.txOf s m = t} := by
  rw [card_eq_sum_card_fiberwise (f := W.txOf s) (t := {t | g t = γ})]
  · refine sum_congr rfl fun t ht => ?_
    congr 1
    ext m
    simp only [mem_filter, mem_univ, true_and] at ht ⊢
    constructor
    · exact fun h => h.2
    · exact fun h => ⟨by rw [h]; exact ht, h⟩
  · intro m hm
    simpa using hm

/-- **Summing transcript TPM over a gene's transcripts gives gene TPM.** -/
theorem sum_txTPM_eq_geneTPM (g : Tx → Gene) (s : Sample) (γ : Gene) :
    ∑ t with g t = γ, W.txTPM (s, t) = W.geneTPM g (s, γ) := by
  simp only [txTPM, geneTPM, partsPerMillion]
  rw [W.card_gene_eq_sum_card_tx g s γ, Nat.cast_sum, mul_sum, sum_div]

/-- The same sum written over a set, as `Table.groupSum` writes it. -/
theorem finsum_txTPM_eq_geneTPM (g : Tx → Gene) (s : Sample) (γ : Gene) :
    ∑ᶠ t ∈ {t | g t = γ}, W.txTPM (s, t) = W.geneTPM g (s, γ) := by
  rw [finsum_mem_eq_finite_toFinset_sum _ (Set.toFinite _), Set.Finite.toFinset_ofPred]
  exact W.sum_txTPM_eq_geneTPM g s γ

/-- **The theorem a certificate cites.** The same result in the shape that
`Table.groupSum` produces: rows keyed by `(sample, transcript)`, restricted to
the rows satisfying `P`, grouped by `(sample, gene)`.

It needs every transcript of the gene to be present (`hP`). If a filter
removed some of a gene's transcripts, this theorem does not apply. -/
theorem groupSum_txTPM_eq_geneTPM (P : Sample × Tx → Prop) (g : Tx → Gene)
    (s : Sample) (γ : Gene) (hP : ∀ t, g t = γ → P (s, t)) :
    ∑ᶠ k ∈ {k : Sample × Tx | P k ∧ (k.1, g k.2) = (s, γ)}, W.txTPM k
      = W.geneTPM g (s, γ) := by
  have hset : {t | P (s, t) ∧ g t = γ} = {t | g t = γ} :=
    Set.ext fun t => ⟨fun h => h.2, fun h => ⟨hP t h, h⟩⟩
  rw [finsum_pair_fiber, hset]
  exact W.finsum_txTPM_eq_geneTPM g s γ

end Molecules

/-- **Load guarantee for a transcript-level quantification table.** It has a
row for every (sample, transcript) pair, and its values stand for `txTPM`. -/
abbrev TxQuant {Sample Tx : Type} (W : Molecules Sample Tx) : Type :=
  Table (Sample × Tx) ℚ (fun _ => True) W.txTPM

end

end Epiform
