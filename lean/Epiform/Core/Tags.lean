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

/-!
# Words for definitions

`@[words "TPM of transcript {t} in sample {s}" "_ (s, t)"]` puts a
plain-language phrase beside a definition, for readers who do not read Lean.
The phrase changes nothing about the definition and Lean does not check it:
it is illustrative only, and the definition is the source of truth.

* The first string is the phrase. A name in braces is a slot.
* The second string says which argument fills which slot: one entry per
  explicit argument, in order. An entry is a slot name, `_` for an argument
  the phrase does not mention, or `(a, b)` for an argument that is a pair.
  It may be left out when the phrase has no slots.
-/

open Lean in
/-- A plain-language phrase for a definition, with the arguments its slots stand for. -/
syntax (name := words) "words " str (str)? : attr

open Lean in
/-- The phrases given with `@[words ...]`: the phrase, then its argument pattern. -/
initialize wordsExt : ParametricAttribute (String × String) ←
  registerParametricAttribute {
    name := `words
    descr := "a plain-language phrase for a definition (illustrative; not checked)"
    getParam := fun _ stx => match stx with
      | `(attr| words $phrase:str $slots:str) => pure (phrase.getString, slots.getString)
      | `(attr| words $phrase:str) => pure (phrase.getString, "")
      | _ => throwError "expected: words \"phrase\" \"argument pattern\""
  }

