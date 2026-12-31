import Epiform.Core.Tags
import Epiform.Quantity.Abundance.Basic
import Epiform.Quantity.Abundance.KnownWrong

/-!
# RNA abundance: TPM

Relative abundance (`Quantity/Abundance`) with the entities read as RNA
molecules and the references as transcripts.

* `txTPM (s, t)`: of the RNA molecules in sample `s`, how many per million are
  copies of transcript `t`.
* `geneTPM g (s, γ)`: of the RNA molecules in sample `s`, how many per million
  are copies of a transcript that `g` assigns to gene `γ`.

Every theorem here is the general abundance theorem under its RNA name.
-/

namespace Epiform

noncomputable section

/-- The RNA molecules in each sample, each matched to the transcript it is a
copy of. `Tx` is the type of transcript references in use. -/
abbrev RnaMolecules (Sample Tx : Type) : Type 1 := SampledEntities Sample Tx

namespace RnaMolecules

variable {Sample Tx Gene : Type} (W : RnaMolecules Sample Tx)

/-- What a transcript-level TPM value at key `(s, t)` stands for. -/
@[words "TPM of transcript {t} in sample {s}" "_ (s, t)"]
def txTPM : Sample × Tx → ℚ := W.abundance

/-- What a gene-level TPM value at key `(s, γ)` stands for, given the
transcript-to-gene map `g`. -/
@[words "TPM of gene {g} in sample {s}, taking each transcript's gene to be {map}" "_ map (s, g)"]
def geneTPM (g : Tx → Gene) : Sample × Gene → ℚ := W.groupedAbundance g

variable [Fintype Tx]

/-- **Summing transcript TPM over a gene's transcripts gives gene TPM.**
This is the theorem a certificate cites. It is stated in the shape
`Table.groupSum` produces, and needs every transcript of the gene to be
present (`hP`). -/
@[meaning_theorem]
theorem groupSum_txTPM_eq_geneTPM (P : Sample × Tx → Prop) (g : Tx → Gene)
    (s : Sample) (γ : Gene) (hP : ∀ t, g t = γ → P (s, t)) :
    ∑ᶠ k ∈ {k : Sample × Tx | P k ∧ (k.1, g k.2) = (s, γ)}, W.txTPM k
      = W.geneTPM g (s, γ) :=
  W.groupSum_abundance_eq_groupedAbundance P g s γ hP

end RnaMolecules

/-- **The mean of a gene's transcript TPMs is not the gene's TPM**, except
when the gene has exactly one transcript or its TPM is zero. -/
@[known_wrong]
theorem KnownWrong.mean_txTPM_eq_geneTPM_iff {Sample Tx Gene : Type} [Fintype Tx]
    (W : RnaMolecules Sample Tx) (P : Sample × Tx → Prop) (g : Tx → Gene)
    (s : Sample) (γ : Gene) (hP : ∀ t, g t = γ → P (s, t)) (hne : ∃ t, g t = γ) :
    (∑ᶠ k ∈ {k : Sample × Tx | P k ∧ (k.1, g k.2) = (s, γ)}, W.txTPM k)
        / (Set.ncard {k : Sample × Tx | P k ∧ (k.1, g k.2) = (s, γ)} : ℚ)
      = W.geneTPM g (s, γ)
    ↔ (Set.ncard {t | g t = γ} = 1 ∨ W.geneTPM g (s, γ) = 0) :=
  KnownWrong.mean_abundance_eq_groupedAbundance_iff W P g s γ hP hne

/-- **`log (1 + the mean of a gene's transcript TPMs)` is not
`log (1 + the gene's TPM)`**, except when the gene has exactly one transcript
or its TPM is zero. -/
@[known_wrong]
theorem KnownWrong.log1p_mean_txTPM_eq_log1p_geneTPM_iff {Sample Tx Gene : Type} [Fintype Tx]
    (W : RnaMolecules Sample Tx) (P : Sample × Tx → Prop) (g : Tx → Gene)
    (s : Sample) (γ : Gene) (hP : ∀ t, g t = γ → P (s, t)) (hne : ∃ t, g t = γ) :
    Real.log (1 + (((∑ᶠ k ∈ {k : Sample × Tx | P k ∧ (k.1, g k.2) = (s, γ)}, W.txTPM k)
        / (Set.ncard {k : Sample × Tx | P k ∧ (k.1, g k.2) = (s, γ)} : ℚ) : ℚ) : ℝ))
      = Real.log (1 + (W.geneTPM g (s, γ) : ℝ))
    ↔ (Set.ncard {t | g t = γ} = 1 ∨ W.geneTPM g (s, γ) = 0) :=
  KnownWrong.log1p_mean_abundance_eq_log1p_groupedAbundance_iff W P g s γ hP hne

/-- **Adding up `log (1 + TPM)` over a gene's transcripts is not
`log (1 + the gene's TPM)`**, except when at most one transcript of the gene
has a nonzero TPM in the sample. -/
@[known_wrong]
theorem KnownWrong.sum_log1p_txTPM_eq_log1p_geneTPM_iff {Sample Tx Gene : Type} [Fintype Tx]
    (W : RnaMolecules Sample Tx) (P : Sample × Tx → Prop) (g : Tx → Gene)
    (s : Sample) (γ : Gene) (hP : ∀ t, g t = γ → P (s, t)) :
    ∑ᶠ k ∈ {k : Sample × Tx | P k ∧ (k.1, g k.2) = (s, γ)}, Real.log (1 + (W.txTPM k : ℝ))
      = Real.log (1 + (W.geneTPM g (s, γ) : ℝ))
    ↔ Set.ncard {t | g t = γ ∧ W.txTPM (s, t) ≠ 0} ≤ 1 :=
  KnownWrong.sum_log1p_abundance_eq_log1p_groupedAbundance_iff W P g s γ hP

/-- **Load guarantee for a transcript-level quantification table.** It has a
row for every (sample, transcript) pair, and its values stand for `txTPM`. -/
abbrev TxQuant {Sample Tx : Type} (W : RnaMolecules Sample Tx) : Type :=
  Table (Sample × Tx) ℚ (fun _ => True) W.txTPM

end

end Epiform
