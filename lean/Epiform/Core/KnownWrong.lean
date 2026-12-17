import Epiform.Core.Rna

/-!
# Known-wrong results

Theorems that say a commonly used operation does *not* give the meaning it is
often taken to give. Each one either exhibits a counterexample or, better,
characterizes exactly when the operation happens to be right.

A report that refutes an output cites one of these by name.
-/

namespace Epiform.KnownWrong

/-- A total divided by a positive count equals the total only when the count
is one or the total is zero. -/
theorem div_eq_self_iff (x : ℚ) (n : ℕ) (hn : 0 < n) :
    x / (n : ℚ) = x ↔ n = 1 ∨ x = 0 := by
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

variable {Sample Tx Gene : Type} [Fintype Tx] (W : Molecules Sample Tx)

/-- **The mean of a gene's transcript TPMs is not the gene's TPM**, except
when the gene has exactly one transcript or its TPM is zero.

Stated in the shape `Table.groupMean` produces. As for the sum, `hP` says no
transcript of the gene was filtered out; `hne` says the gene has a transcript. -/
theorem mean_txTPM_eq_geneTPM_iff (P : Sample × Tx → Prop) (g : Tx → Gene)
    (s : Sample) (γ : Gene) (hP : ∀ t, g t = γ → P (s, t)) (hne : ∃ t, g t = γ) :
    (∑ᶠ k ∈ {k : Sample × Tx | P k ∧ (k.1, g k.2) = (s, γ)}, W.txTPM k)
        / (Set.ncard {k : Sample × Tx | P k ∧ (k.1, g k.2) = (s, γ)} : ℚ)
      = W.geneTPM g (s, γ)
    ↔ (Set.ncard {t | g t = γ} = 1 ∨ W.geneTPM g (s, γ) = 0) := by
  have hset : {t | P (s, t) ∧ g t = γ} = {t | g t = γ} :=
    Set.ext fun t => ⟨fun h => h.2, fun h => ⟨hP t h, h⟩⟩
  rw [W.groupSum_txTPM_eq_geneTPM P g s γ hP, ncard_pair_fiber, hset]
  exact div_eq_self_iff _ _ ((Set.ncard_pos (Set.toFinite _)).mpr hne)

/-! ## The condition can fail: a two-molecule world

One sample, two molecules, two transcripts (one molecule each), one gene.
The gene's TPM is 1,000,000 and it has two transcripts, so by the theorem
above the mean is wrong. This shows the result is a real refutation. -/

/-- The two-molecule world. -/
def toyWorld : Molecules Unit Bool where
  Mol := fun _ => Bool
  txOf := fun _ m => m

theorem toy_mean_ne_geneTPM :
    ¬ (Set.ncard {t : Bool | (fun _ => ()) t = ()} = 1
        ∨ toyWorld.geneTPM (fun _ => ()) ((), ()) = 0) := by
  simp [Molecules.geneTPM, Molecules.partsPerMillion, toyWorld]
  exact ⟨⟨true, Finset.mem_univ _⟩, by decide⟩

end Epiform.KnownWrong
