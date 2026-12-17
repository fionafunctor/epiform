import Mathlib

/-!
# Verdicts

The three things that can be proved about an output (spec property M9).
A table's computed meaning is compared with the goal meaning only on the
keys the table actually has (`dom`).
-/

namespace Epiform

variable {K V : Type}

/-- **Certified.** On every key the table has, the computed meaning equals the goal. -/
def Agrees (dom : K → Prop) (computed goal : K → V) : Prop :=
  ∀ k, dom k → computed k = goal k

/-- **Refuted by counterexample.** Some key the table has gets a meaning other than the goal. -/
def Refutes (dom : K → Prop) (computed goal : K → V) : Prop :=
  ∃ k, dom k ∧ computed k ≠ goal k

/-- **Refuted by characterization.** The computed meaning equals the goal exactly
at the keys where condition `C` holds. -/
def Characterizes (dom : K → Prop) (computed goal : K → V) (C : K → Prop) : Prop :=
  ∀ k, dom k → (computed k = goal k ↔ C k)

variable {dom : K → Prop} {computed goal : K → V} {C : K → Prop}

/-- A counterexample rules out certification. -/
theorem Refutes.not_agrees (h : Refutes dom computed goal) : ¬ Agrees dom computed goal := by
  obtain ⟨k, hk, hne⟩ := h
  exact fun ha => hne (ha k hk)

/-- Under a characterization, the output is right exactly when the condition
holds at every key the table has. -/
theorem Characterizes.agrees_iff (h : Characterizes dom computed goal C) :
    Agrees dom computed goal ↔ ∀ k, dom k → C k :=
  ⟨fun ha k hk => (h k hk).mp (ha k hk), fun hc k hk => (h k hk).mpr (hc k hk)⟩

end Epiform
