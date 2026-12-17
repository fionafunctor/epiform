import Epiform.Quantity.Abundance.Basic

/-!
# Known-wrong results about relative abundance

Theorems that say a commonly used operation does *not* give the meaning it is
often taken to give. Each one either exhibits a counterexample or, better,
characterizes exactly when the operation happens to be right.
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

variable {Sample Ref Group : Type} [Fintype Ref] (W : SampledEntities Sample Ref)

/-- **The mean of a group's abundances is not the group's abundance**, except
when the group has exactly one reference or its abundance is zero.

Stated in the shape `Table.groupMean` produces. `hP` says no reference of the
group was filtered out; `hne` says the group has a reference. -/
theorem mean_abundance_eq_groupedAbundance_iff (P : Sample × Ref → Prop) (g : Ref → Group)
    (s : Sample) (c : Group) (hP : ∀ r, g r = c → P (s, r)) (hne : ∃ r, g r = c) :
    (∑ᶠ k ∈ {k : Sample × Ref | P k ∧ (k.1, g k.2) = (s, c)}, W.abundance k)
        / (Set.ncard {k : Sample × Ref | P k ∧ (k.1, g k.2) = (s, c)} : ℚ)
      = W.groupedAbundance g (s, c)
    ↔ (Set.ncard {r | g r = c} = 1 ∨ W.groupedAbundance g (s, c) = 0) := by
  have hset : {r | P (s, r) ∧ g r = c} = {r | g r = c} :=
    Set.ext fun r => ⟨fun h => h.2, fun h => ⟨hP r h, h⟩⟩
  rw [W.groupSum_abundance_eq_groupedAbundance P g s c hP, ncard_pair_fiber, hset]
  exact div_eq_self_iff _ _ ((Set.ncard_pos (Set.toFinite _)).mpr hne)

/-! ## The condition can fail: a two-entity world

One sample, two entities, two references (one entity each), one group. The
group's abundance is 1,000,000 and it has two references, so by the theorem
above the mean is wrong. This shows the result is a real refutation. -/

/-- The two-entity world. -/
def toyWorld : SampledEntities Unit Bool where
  Entity := fun _ => Bool
  referenceOf := fun _ e => e

theorem toy_mean_ne_groupedAbundance :
    ¬ (Set.ncard {r : Bool | (fun _ => ()) r = ()} = 1
        ∨ toyWorld.groupedAbundance (fun _ => ()) ((), ()) = 0) := by
  simp [SampledEntities.groupedAbundance, SampledEntities.partsPerMillion, toyWorld]
  exact ⟨⟨true, Finset.mem_univ _⟩, by decide⟩

end Epiform.KnownWrong
