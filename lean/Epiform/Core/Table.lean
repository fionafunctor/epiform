import Epiform.Core.Verdict

/-!
# Tables tagged by their meaning

`Table K V dom den` is the type of a table
* whose rows are identified by a key of type `K`,
* whose values have type `V`,
* which has a row exactly for the keys `k` with `dom k`,
* and whose value at key `k` stands for `den k` ("den" = denotation).

A table holds no data. Lean never sees rows. `dom` and `den` are *phantom*
parameters: they appear only in the type.

Each operation below states, in its type, the keys, domain and meaning of its
result. Lean's type checker works these out; no proof is written per step
(spec property M2). The only proofs are about the final table (`certify`).

The constructors are private. Outside this file a table can only be
* assumed (a *load guarantee*, which the certificate lists), or
* built from other tables with the operations in this file.
-/

namespace Epiform

noncomputable section

/-- A table with keys `K`, values `V`, rows for the keys in `dom`, meaning `den`. -/
structure Table (K V : Type) (dom : K → Prop) (den : K → V) where
  private mk ::

/-- A table whose value type depends on the key (needed for files such as a GTF,
where different kinds of row carry different attributes). -/
structure DTable (K : Type) (V : K → Type) (dom : K → Prop) (den : (k : K) → V k) where
  private mk ::

namespace Table

/-- The keys this table has a row for. -/
abbrev dom {K V : Type} {d : K → Prop} {m : K → V} (_t : Table K V d m) : K → Prop := d

/-- What this table's values stand for. -/
abbrev den {K V : Type} {d : K → Prop} {m : K → V} (_t : Table K V d m) : K → V := m

variable {K K' V V' A B : Type} {dom : K → Prop} {den : K → V}

/-! ## The closing steps (these need proofs) -/

/-- **Certify.** Relabel a table with a goal meaning, given a proof that the
computed meaning agrees with the goal on every key the table has. -/
def certify {goal : K → V} (_t : Table K V dom den) (_h : Agrees dom den goal) :
    Table K V dom goal := ⟨⟩

/-- Restate the domain in an equivalent form. -/
def restate {dom' : K → Prop} (_t : Table K V dom den) (_h : ∀ k, dom k ↔ dom' k) :
    Table K V dom' den := ⟨⟩

/-! ## Operations (no proofs: the type states the result) -/

/-- **Filter.** Keep the rows where `p key value` holds. The meaning is
unchanged; the domain shrinks. -/
def filter (_t : Table K V dom den) (p : K → V → Prop) :
    Table K V (fun k => dom k ∧ p k (den k)) den := ⟨⟩

/-- **Map values.** Apply `f` to every value (a column-wise computation, or
selecting some of the value columns). Keys and domain are unchanged. -/
def mapValues (_t : Table K V dom den) (f : V → V') :
    Table K V' dom (fun k => f (den k)) := ⟨⟩

/-- **Lookup join.** For each row of `t`, look up `key k` in the table `m` and
attach what is found. `m` must be keyed by exactly the type `A` that `key`
produces. Rows of `t` with no match in `m` are dropped (inner join). For a left join
see `leftJoin`. -/
def lookupJoin {domM : A → Prop} {g : A → B}
    (_t : Table K V dom den) (key : K → A) (_m : Table A B domM g) :
    Table K (V × B) (fun k => dom k ∧ domM (key k)) (fun k => (den k, g (key k))) := ⟨⟩

/-- **Left join, as it really is.** Every row of `t` is kept. A row whose key
is not found in `m` gets no looked-up value (`none`). This definition exists
to state `leftJoinRaw_covered`; pipelines use `leftJoin`. -/
def leftJoinRaw {domM : A → Prop} {g : A → B}
    (_t : Table K V dom den) (key : K → A) (_m : Table A B domM g) :
    Table K (V × Option B) dom
      (fun k => (den k, open scoped Classical in
        if domM (key k) then some (g (key k)) else none)) := ⟨⟩

/-- **A covered left join is the inner join.** If every key `t` has is found
in `m`, then the left join keeps exactly the rows the inner join keeps, and
every looked-up value is present and is the inner join's value. -/
theorem leftJoinRaw_covered {domM : A → Prop} {g : A → B}
    (t : Table K V dom den) (key : K → A) (m : Table A B domM g)
    (h : ∀ k, dom k → domM (key k)) :
    (∀ k, (t.leftJoinRaw key m).dom k ↔ (t.lookupJoin key m).dom k) ∧
    ∀ k, dom k → (t.leftJoinRaw key m).den k
      = ((t.lookupJoin key m).den k).map id some := by
  refine ⟨fun k => ⟨fun hk => ⟨hk, h k hk⟩, fun hk => hk.1⟩, fun k hk => ?_⟩
  simp [h k hk]

/-- **Left join.** Usable only where every key of `t` is known to be found in
`m`. That condition is tried automatically at the point of use; where it
cannot be established, the pipeline does not type-check at this step. By
`leftJoinRaw_covered`, the result is then the same table as the inner join. -/
def leftJoin {domM : A → Prop} {g : A → B}
    (_t : Table K V dom den) (key : K → A) (_m : Table A B domM g)
    (_covered : ∀ k, dom k → domM (key k) := by intros; trivial) :
    Table K (V × B) dom (fun k => (den k, g (key k))) := ⟨⟩

/-- **Group by and sum.** Group rows by `key` (which may use the row's key and
its values), and sum `val` within each group. The summed values may be of any
type that has an addition: rationals for TPM, reals once a logarithm has been
taken. -/
def groupSum {M : Type} [AddCommMonoid M] (_t : Table K V dom den) (key : K → V → K')
    (val : V → M) :
    Table K' M (fun k' => ∃ k, dom k ∧ key k (den k) = k')
      (fun k' => ∑ᶠ k ∈ {k | dom k ∧ key k (den k) = k'}, val (den k)) := ⟨⟩

/-- **Group by and average.** As `groupSum`, divided by the number of rows in the group. -/
def groupMean (_t : Table K V dom den) (key : K → V → K') (val : V → ℚ) :
    Table K' ℚ (fun k' => ∃ k, dom k ∧ key k (den k) = k')
      (fun k' => (∑ᶠ k ∈ {k | dom k ∧ key k (den k) = k'}, val (den k))
        / (Set.ncard {k | dom k ∧ key k (den k) = k'} : ℚ)) := ⟨⟩

end Table

namespace DTable

variable {K K' : Type} {V : K → Type} {dom : K → Prop} {den : (k : K) → V k}

/-- **Select rows of one kind and re-key them.** `ι` says which row of the
original table each new key refers to. It must be injective: different new
keys are different rows. -/
def reindex (_t : DTable K V dom den) (ι : K' → K) (_hι : Function.Injective ι) :
    DTable K' (fun k' => V (ι k')) (fun k' => dom (ι k')) (fun k' => den (ι k')) := ⟨⟩

/-- A table whose value type happens not to depend on the key is an ordinary table. -/
def toTable {W : Type} {dom : K → Prop} {den : K → W}
    (_t : DTable K (fun _ => W) dom den) : Table K W dom den := ⟨⟩

end DTable

end

end Epiform
