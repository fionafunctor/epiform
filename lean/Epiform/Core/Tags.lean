import Lean

/-!
# Labels for theorems a certificate may cite

A label marks a library theorem as one a certificate lists by name when a
proof uses it. A label changes nothing about the theorem. Putting a label on a
theorem is a review decision: it says "this is a result a reader of a
certificate should be shown".

The list a certificate shows *explains* a verdict. It is not what makes the
verdict true: that is Lean's check of the proof against the goal. A correct
proof may use no labelled theorem, and then the list is empty.
-/

/-- A theorem stating what an operation's result means (for example: summing
transcript-level TPM over a gene's transcripts gives gene-level TPM). -/
register_label_attr meaning_theorem

/-- A theorem stating exactly when a commonly used but generally wrong
operation gives the right result (for example: the mean in place of the sum). -/
register_label_attr known_wrong
