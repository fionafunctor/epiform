# Decision log

Dated decisions, newest last. "Jane" is the maintainer. Earlier decisions (Dec 1-11, 2026) are recorded in `docs/vision.md` §5.9 and in the spec. This log starts at the pivot.

## 2026-12-12 to 2026-12-13: pivot to meaning-typed tables

- **Prototype scope.** The leakage demo is dropped from the prototype and deferred. The prototype is one demo: transcript-level TPM summed to gene level, where one framework catches a release mismatch and a wrong aggregation, and Lean proves the sum is right.
- **How to describe it.** Jane: "the simpler checks fall out of the same framework that we already need for the deeper ones without needing their own extra bits added on top of it." The mathematics of aggregation is prior art; the claim is the combination and the mechanization.
- **Encoding.** A table's Lean type carries its key type, value type and meaning (`den`, short for denotation) as a phantom index. Each operation computes the meaning of its result by type checking, with no proof. The only proof is one final equation: computed meaning = goal meaning.
- **Derived over declared.** Meanings and rules that can be derived are preferred to declared ones. Declared rules are a backup.
- **Trust boundary.** No parsing in Lean. Trust starts at a "load" guarantee per file kind and release, and every guarantee used appears on the certificate as an assumption.
- **Lean never sees data.** Wrapper-side run-time checks are fine and reach Lean as recorded facts. No dataframe is loaded into Lean.
- **IDs.** An ID together with its release is treated as its own transcript. The name-versus-referent question is parked.
- **Release mismatch** is a type mismatch that arrives by derivation from the files, with no user labels.
- **Known-wrong library.** A small library of known-wrong results. The system distinguishes a counterexample from a characterization ("equal exactly when C"). An LLM loop that switches to proving wrongness is long-term.
- **Verdicts.** Exactly one of: certified, refuted, undetermined.
- **Missing coverage.** When the map is missing IDs that the data has, the output is uncertified.
- **Filters.** A filter is the restriction of the table's function to the subset of its domain where the condition holds.
- **Meanings in the knowledge base.** The knowledge base stores the name of a Lean definition for a meaning; Lean owns the definition.
- **Proofs.** In the prototype an LLM writes the final proof and picks the known-wrong theorem. A saved proof file is reused for as long as it still compiles against the regenerated file. Custom tactics come later.
- **Estimates.** A phantom flag mirrored in the knowledge graph; error safety is a property of the operation; `log1p` is one primitive. Nice-to-have for the prototype.
- **Stance on accuracy.** Reasoning is only valid up to the accuracy of the experimental data. Epiform stays aware of that and makes it as visible to the user as possible.
- **Spec approved** by Jane on 2026-12-13.

## 2026-12-14

- **Name.** The project is renamed from Maceratus to Epiform (epistemology + formalization; "epi" also meaning "over").
- **Repository.** Public from the first commit.
- **Lean sketches build** on the maintainer's machine (Lean 4.37.0-rc2 with Mathlib).
- **License.** MIT (Jane: Astera recommends MIT or more open for open-science outputs).
- **Import shorthand.** `import epiform as ef`, replacing `mc`.
- **Plan.** The prototype plan is public, in `docs/plans/`.
