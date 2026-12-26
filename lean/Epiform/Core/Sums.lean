import Mathlib

/-!
# Sums over groups

Bookkeeping lemmas that turn "sum over all rows `(s, a)` that land in group
`(s₀, b)`" into "sum over the `a` whose group is `b`".

`∑ᶠ k ∈ s, f k` is the sum of `f` over the set `s`. (It is defined to be zero
if infinitely many terms are nonzero; the theorems that matter assume finiteness.)
-/

namespace Epiform

variable {S A B : Type}

/-- Rows keyed by `(s, a)` and grouped by `(s, g a)`: the rows in group
`(s₀, b)` are exactly the `(s₀, a)` with `g a = b`. -/
theorem bijOn_pair_fiber (P : S × A → Prop) (g : A → B) (s₀ : S) (b : B) :
    Set.BijOn (fun a => (s₀, a)) {a | P (s₀, a) ∧ g a = b}
      {k : S × A | P k ∧ (k.1, g k.2) = (s₀, b)} := by
  refine ⟨?_, ?_, ?_⟩
  · intro a h
    exact ⟨h.1, by rw [h.2]⟩
  · intro a _ a' _ h
    exact (Prod.mk.inj h).2
  · rintro ⟨s, a⟩ ⟨hP, hk⟩
    obtain ⟨rfl, hg⟩ := Prod.mk.inj hk
    exact ⟨a, ⟨hP, hg⟩, rfl⟩

/-- Summing over the rows of group `(s₀, b)`. -/
theorem finsum_pair_fiber {M : Type} [AddCommMonoid M]
    (P : S × A → Prop) (g : A → B) (f : S × A → M) (s₀ : S) (b : B) :
    ∑ᶠ k ∈ {k : S × A | P k ∧ (k.1, g k.2) = (s₀, b)}, f k
      = ∑ᶠ a ∈ {a | P (s₀, a) ∧ g a = b}, f (s₀, a) :=
  (finsum_mem_eq_of_bijOn _ (bijOn_pair_fiber P g s₀ b) fun _ _ => rfl).symm

/-- Counting the rows of group `(s₀, b)`. -/
theorem ncard_pair_fiber (P : S × A → Prop) (g : A → B) (s₀ : S) (b : B) :
    Set.ncard {k : S × A | P k ∧ (k.1, g k.2) = (s₀, b)}
      = Set.ncard {a | P (s₀, a) ∧ g a = b} :=
  (bijOn_pair_fiber P g s₀ b).ncard_eq.symm

end Epiform
