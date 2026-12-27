import Epiform.Core.Table
import Epiform.Core.Sums

/-!
# Relative abundance

A domain-free notion. In each sample there are finitely many *entities* (the
physical things), and each entity is matched to a *reference* (the catalogue
entry it is an instance of). Nobody lists or counts the entities: they are
what the numbers are *about*.

* `abundance (s, r)`: of the entities in sample `s`, how many per million are
  matched to reference `r`.
* `groupedAbundance g (s, c)`: of the entities in sample `s`, how many per
  million are matched to a reference that `g` puts in group `c`.

Main result: adding up `abundance` over the references in a group gives
`groupedAbundance`. Nothing here mentions RNA, genes or any other domain.

Outside terms. The entity/reference split follows Reactome's distinction
between a physical entity and the reference entity it is matched to.
-/

namespace Epiform

open Finset
open scoped Classical

noncomputable section

/-- The entities in each sample, and the reference each one is matched to. -/
structure SampledEntities (Sample Ref : Type) where
  /-- The entities in sample `s`. -/
  Entity : Sample → Type
  /-- Each sample has finitely many. -/
  [finEntity : ∀ s, Fintype (Entity s)]
  /-- The reference an entity is matched to. -/
  referenceOf : ∀ s, Entity s → Ref

attribute [instance] SampledEntities.finEntity

namespace SampledEntities

variable {Sample Ref Group : Type} (W : SampledEntities Sample Ref)

/-- Parts per million of sample `s`'s entities that satisfy `P`. -/
def partsPerMillion (s : Sample) (P : W.Entity s → Prop) : ℚ :=
  10 ^ 6 * (#{e | P e} : ℚ) / (Fintype.card (W.Entity s) : ℚ)

/-- Parts per million of sample `s`'s entities matched to reference `r`. -/
def abundance : Sample × Ref → ℚ :=
  fun p => W.partsPerMillion p.1 (fun e => W.referenceOf p.1 e = p.2)

/-- Parts per million of sample `s`'s entities whose reference `g` puts in group `c`. -/
def groupedAbundance (g : Ref → Group) : Sample × Group → ℚ :=
  fun p => W.partsPerMillion p.1 (fun e => g (W.referenceOf p.1 e) = p.2)

/-- An abundance is never negative. -/
theorem abundance_nonneg (k : Sample × Ref) : 0 ≤ W.abundance k := by
  unfold abundance partsPerMillion
  positivity

/-- A grouped abundance is never negative. -/
theorem groupedAbundance_nonneg (g : Ref → Group) (k : Sample × Group) :
    0 ≤ W.groupedAbundance g k := by
  unfold groupedAbundance partsPerMillion
  positivity

variable [Fintype Ref]

/-- Counting a group's entities equals counting them reference by reference
and adding up over the group's references. -/
theorem card_group_eq_sum_card_ref (g : Ref → Group) (s : Sample) (c : Group) :
    #{e : W.Entity s | g (W.referenceOf s e) = c}
      = ∑ r with g r = c, #{e : W.Entity s | W.referenceOf s e = r} := by
  rw [card_eq_sum_card_fiberwise (f := W.referenceOf s) (t := {r | g r = c})]
  · refine sum_congr rfl fun r hr => ?_
    congr 1
    ext e
    simp only [mem_filter, mem_univ, true_and] at hr ⊢
    constructor
    · exact fun h => h.2
    · exact fun h => ⟨by rw [h]; exact hr, h⟩
  · intro e he
    simpa using he

/-- **Abundance adds up along any grouping of references.** -/
theorem sum_abundance_eq_groupedAbundance (g : Ref → Group) (s : Sample) (c : Group) :
    ∑ r with g r = c, W.abundance (s, r) = W.groupedAbundance g (s, c) := by
  simp only [abundance, groupedAbundance, partsPerMillion]
  rw [W.card_group_eq_sum_card_ref g s c, Nat.cast_sum, mul_sum, sum_div]

/-- The same sum written over a set, as `Table.groupSum` writes it. -/
theorem finsum_abundance_eq_groupedAbundance (g : Ref → Group) (s : Sample) (c : Group) :
    ∑ᶠ r ∈ {r | g r = c}, W.abundance (s, r) = W.groupedAbundance g (s, c) := by
  rw [finsum_mem_eq_finite_toFinset_sum _ (Set.toFinite _), Set.Finite.toFinset_ofPred]
  exact W.sum_abundance_eq_groupedAbundance g s c

/-- The same result in the shape that `Table.groupSum` produces: rows keyed by
`(sample, reference)`, restricted to the rows satisfying `P`, grouped by
`(sample, group)`.

It needs every reference of the group to be present (`hP`). If a filter
removed some of a group's references, this theorem does not apply. -/
theorem groupSum_abundance_eq_groupedAbundance (P : Sample × Ref → Prop) (g : Ref → Group)
    (s : Sample) (c : Group) (hP : ∀ r, g r = c → P (s, r)) :
    ∑ᶠ k ∈ {k : Sample × Ref | P k ∧ (k.1, g k.2) = (s, c)}, W.abundance k
      = W.groupedAbundance g (s, c) := by
  have hset : {r | P (s, r) ∧ g r = c} = {r | g r = c} :=
    Set.ext fun r => ⟨fun h => h.2, fun h => ⟨hP r h, h⟩⟩
  rw [finsum_pair_fiber, hset]
  exact W.finsum_abundance_eq_groupedAbundance g s c

end SampledEntities

end

end Epiform
