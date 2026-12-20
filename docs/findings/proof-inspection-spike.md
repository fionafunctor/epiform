# Finding: Lean can report what a proof did (Dec 19, 2026)

Question: can the certificate's facts about a proof come from Lean itself,
instead of from comments in the proof file?

Answer: yes, on the cases tried. Scratch files are in
`spikes/proof-inspection/` (Lean 4.37.0-rc2). They are not part of the package
and are not built by `lake build`.

## What was done

* `Tags.lean` declares two labels, `meaning_theorem` and `known_wrong`.
* `TagUse.lean` puts the first on `RnaMolecules.groupSum_txTPM_eq_geneTPM` and
  the second on `KnownWrong.mean_txTPM_eq_geneTPM_iff`, without editing the
  library.
* `Inspect.lean` imports a compiled proof file and, for each theorem in it,
  prints as JSON: the head of its statement, the condition when the statement
  is a `Characterizes`, the labelled theorems its proof uses (following helper
  lemmas, stopping at a labelled theorem), and its axioms.

## Results

| Proof file | Statement head | Labelled theorems found | Condition |
| --- | --- | --- | --- |
| A1 golden | `Goal_claim` | meaning: `groupSum_txTPM_eq_geneTPM` | none |
| A2 golden | `Characterizes` | known-wrong: `mean_txTPM_eq_geneTPM_iff` | `fun p => {t \| G.geneOf 38 t = p.2}.ncard = 1 ∨ W.geneTPM (G.geneOf 38) p = 0` |
| A1 through a helper lemma | `Goal_claim` | meaning: `groupSum_txTPM_eq_geneTPM` | none |
| A1 proved from the unlabelled general theorem | `Goal_claim` | none | none |

Axioms were the three standard ones in every case.

## Notes

* A label can be attached to a theorem from a later file, so labelling does
  not require editing the file the theorem is in.
* Lean prints the A2 condition with `{...}.ncard`, where the hand-written
  golden certificate has `Set.ncard {...}`. Same meaning, different text.
* The fourth row shows the list can be empty for a correct proof: the list
  explains a verdict; Lean's check of the proof is what justifies it.

## Not tried

A proof that mentions a labelled theorem without needing it. A `Falsifies`
statement. A proof file with several goals. Any toolchain but the pinned one.
