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

/-! ## Sums of `log (1 + x)`

For non-negative numbers, `∏ (1 + xᵢ) ≥ 1 + ∑ xᵢ`, with equality only when the
cross terms vanish, that is, when at most one `xᵢ` is nonzero. Taking
logarithms turns the product into a sum of `log (1 + xᵢ)`. -/

open Finset in
/-- For non-negative `x`, the product of the `1 + x i` is at least `1 + ∑ x i`,
and equals it exactly when at most one `x i` is nonzero. -/
theorem prod_one_add_eq_iff {ι : Type} (s : Finset ι) (x : ι → ℝ) (hx : ∀ i ∈ s, 0 ≤ x i) :
    (1 + ∑ i ∈ s, x i ≤ ∏ i ∈ s, (1 + x i)) ∧
    (∏ i ∈ s, (1 + x i) = 1 + ∑ i ∈ s, x i
      ↔ ∀ i ∈ s, ∀ j ∈ s, x i ≠ 0 → x j ≠ 0 → i = j) := by
  classical
  induction s using Finset.induction_on with
  | empty => simp
  | insert a s ha ih =>
    have hxa : 0 ≤ x a := hx a (mem_insert_self a s)
    have hxs : ∀ i ∈ s, 0 ≤ x i := fun i hi => hx i (mem_insert_of_mem hi)
    obtain ⟨hge, hiff⟩ := ih hxs
    have hS : 0 ≤ ∑ i ∈ s, x i := sum_nonneg hxs
    rw [prod_insert ha, sum_insert ha]
    set P := ∏ i ∈ s, (1 + x i)
    set S := ∑ i ∈ s, x i
    refine ⟨by nlinarith [mul_nonneg hxa hS], ?_, ?_⟩
    · intro h
      have h1 : P = 1 + S := by nlinarith [mul_nonneg hxa (by linarith : 0 ≤ P - 1)]
      have h2 : x a * S = 0 := by rw [h1] at h; nlinarith
      have hs := hiff.mp h1
      have hzero : x a = 0 ∨ ∀ i ∈ s, x i = 0 :=
        (mul_eq_zero.mp h2).imp_right (sum_eq_zero_iff_of_nonneg hxs).mp
      intro i hi j hj hxi hxj
      rcases mem_insert.mp hi with rfl | hi' <;> rcases mem_insert.mp hj with rfl | hj'
      · rfl
      · exact hzero.elim (fun h0 => absurd h0 hxi) fun h0 => absurd (h0 j hj') hxj
      · exact hzero.elim (fun h0 => absurd h0 hxj) fun h0 => absurd (h0 i hi') hxi
      · exact hs i hi' j hj' hxi hxj
    · intro h
      have h1 : P = 1 + S := hiff.mpr fun i hi j hj =>
        h i (mem_insert_of_mem hi) j (mem_insert_of_mem hj)
      by_cases h0 : x a = 0
      · rw [h0, h1]; ring
      · have hall : ∀ i ∈ s, x i = 0 := fun i hi => by
          by_contra hne
          exact ha (h a (mem_insert_self a s) i (mem_insert_of_mem hi) h0 hne ▸ hi)
        have hS0 : S = 0 := sum_eq_zero hall
        rw [h1, hS0]; ring

open Finset in
/-- **A sum of `log (1 + x i)` is `log (1 + ∑ x i)` only when at most one
`x i` is nonzero** (for non-negative `x`). Uses that the logarithm of a
product is the sum of the logarithms, and that the logarithm is one-to-one on
positive numbers. -/
theorem sum_log_one_add_eq_iff {ι : Type} (s : Finset ι) (x : ι → ℝ) (hx : ∀ i ∈ s, 0 ≤ x i) :
    ∑ i ∈ s, Real.log (1 + x i) = Real.log (1 + ∑ i ∈ s, x i)
      ↔ ∀ i ∈ s, ∀ j ∈ s, x i ≠ 0 → x j ≠ 0 → i = j := by
  have hne : ∀ i ∈ s, 1 + x i ≠ 0 := fun i hi => by have := hx i hi; positivity
  have hp : 0 < ∏ i ∈ s, (1 + x i) := prod_pos fun i hi => by have := hx i hi; positivity
  have hq : 0 < 1 + ∑ i ∈ s, x i := by have := sum_nonneg hx; positivity
  rw [← Real.log_prod hne, ← (prod_one_add_eq_iff s x hx).2]
  exact ⟨fun h => Real.log_injOn_pos (Set.mem_Ioi.mpr hp) (Set.mem_Ioi.mpr hq) h,
    fun h => by rw [h]⟩

/-- `log (1 + ·)` is one-to-one on non-negative numbers: applying it at the end
of a computation neither hides a difference nor creates one. -/
theorem log_one_add_eq_iff {x y : ℝ} (hx : 0 ≤ x) (hy : 0 ≤ y) :
    Real.log (1 + x) = Real.log (1 + y) ↔ x = y :=
  ⟨fun h => by
      have := Real.log_injOn_pos (Set.mem_Ioi.mpr (by positivity : (0 : ℝ) < 1 + x))
        (Set.mem_Ioi.mpr (by positivity : (0 : ℝ) < 1 + y)) h
      linarith,
    fun h => by rw [h]⟩

variable {Sample Ref Group : Type} [Fintype Ref] (W : SampledEntities Sample Ref)

open scoped Classical in
/-- **Adding up `log (1 + abundance)` over a group is not `log (1 + the
group's abundance)`**, except when at most one reference of the group has a
nonzero abundance in the sample.

Stated in the shape `Table.groupSum` produces after `log (1 + ·)` has been
applied to the values. `hP` says no reference of the group was filtered out. -/
theorem sum_log1p_abundance_eq_log1p_groupedAbundance_iff (P : Sample × Ref → Prop)
    (g : Ref → Group) (s : Sample) (c : Group) (hP : ∀ r, g r = c → P (s, r)) :
    ∑ᶠ k ∈ {k : Sample × Ref | P k ∧ (k.1, g k.2) = (s, c)}, Real.log (1 + (W.abundance k : ℝ))
      = Real.log (1 + (W.groupedAbundance g (s, c) : ℝ))
    ↔ Set.ncard {r | g r = c ∧ W.abundance (s, r) ≠ 0} ≤ 1 := by
  have hset : {r | P (s, r) ∧ g r = c} = {r | g r = c} :=
    Set.ext fun r => ⟨fun h => h.2, fun h => ⟨hP r h, h⟩⟩
  have hsum : (W.groupedAbundance g (s, c) : ℝ)
      = ∑ r ∈ Finset.univ.filter (fun r => g r = c), (W.abundance (s, r) : ℝ) := by
    rw [← W.sum_abundance_eq_groupedAbundance g s c]; push_cast; rfl
  rw [finsum_pair_fiber, hset, finsum_mem_eq_finite_toFinset_sum _ (Set.toFinite _),
    Set.Finite.toFinset_ofPred, hsum,
    sum_log_one_add_eq_iff _ _ (fun r _ => by exact_mod_cast W.abundance_nonneg (s, r)),
    Set.ncard_le_one (Set.toFinite _)]
  simp only [Finset.mem_filter, Finset.mem_univ, true_and, ne_eq, Rat.cast_eq_zero,
    Set.mem_ofPred_eq]
  exact ⟨fun h a ha b hb => h a ha.1 b hb.1 ha.2 hb.2,
    fun h i hi j hj hxi hxj => h i ⟨hi, hxi⟩ j ⟨hj, hxj⟩⟩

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

/-- **`log (1 + the mean of a group's abundances)` is not `log (1 + the group's
abundance)`**, except when the group has exactly one reference or its
abundance is zero: the condition of `mean_abundance_eq_groupedAbundance_iff`,
unchanged by the logarithm. -/
theorem log1p_mean_abundance_eq_log1p_groupedAbundance_iff (P : Sample × Ref → Prop)
    (g : Ref → Group) (s : Sample) (c : Group) (hP : ∀ r, g r = c → P (s, r))
    (hne : ∃ r, g r = c) :
    Real.log (1 + (((∑ᶠ k ∈ {k : Sample × Ref | P k ∧ (k.1, g k.2) = (s, c)}, W.abundance k)
        / (Set.ncard {k : Sample × Ref | P k ∧ (k.1, g k.2) = (s, c)} : ℚ) : ℚ) : ℝ))
      = Real.log (1 + (W.groupedAbundance g (s, c) : ℝ))
    ↔ (Set.ncard {r | g r = c} = 1 ∨ W.groupedAbundance g (s, c) = 0) := by
  have hmean : (0 : ℚ) ≤ (∑ᶠ k ∈ {k : Sample × Ref | P k ∧ (k.1, g k.2) = (s, c)}, W.abundance k)
      / (Set.ncard {k : Sample × Ref | P k ∧ (k.1, g k.2) = (s, c)} : ℚ) :=
    div_nonneg (finsum_nonneg fun k => finsum_nonneg fun _ => W.abundance_nonneg k)
      (Nat.cast_nonneg _)
  have hgroup : (0 : ℚ) ≤ W.groupedAbundance g (s, c) := W.groupedAbundance_nonneg g (s, c)
  rw [log_one_add_eq_iff (Rat.cast_nonneg.mpr hmean) (Rat.cast_nonneg.mpr hgroup), Rat.cast_inj]
  exact mean_abundance_eq_groupedAbundance_iff W P g s c hP hne

/-! ## The condition can fail: a two-entity world

One sample, two entities, two references (one entity each), one group. The
group's abundance is 1,000,000 and it has two references, so by the theorem
above the mean is wrong. This shows the condition can really fail. -/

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
