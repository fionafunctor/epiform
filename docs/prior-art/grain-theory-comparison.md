# Grain Theory vs. meaning-tagged tables

Revised Dec 12 2026 after reading the full paper and looking at the Lean repository. Written for the thread "Design Lean schemas for scientific datasets". The first version of this file was based on partial, summarized fetches; this version replaces it.

## What was read, and how

| Source | Coverage | How |
|---|---|---|
| Karayannidis, *Grain Theory: Type-Level Granularity Correctness in Data Pipelines* (PDF supplied by Jane, 53 pages plus appendices) | Sections 7 to 13 read in full as extracted text. Sections 1 to 6 known from the earlier summarized fetch, plus targeted searches of the full text. Appendices not read. | `pdftotext`, then direct reading |
| Repository `nkarag/grain-theory-artifacts` (commit 55e9fb1, Nov 22 2026, MIT) | README, the core axiom file `GrainTheory/Basic.lean` (first 90 lines), the type-class encoding `GrainedData.lean`, file listing, a search for `sorry` | Cloned; **not built** |
| Karayannidis, *Pipeline Denotational Design*, arXiv 2608.12375 (companion paper) | Sections 1 to 6.5, summarized fetch only | Unchanged from first version |

## Their approach in brief

- **Grain** of a type R: a type G isomorphic to R and structurally irreducible. Informally "what one row represents".
- **Relations between grains**: equal, finer/coarser (a surjection), incomparable. A lattice with Armstrong-style axioms, complete on product types.
- **One rule per relational operation** (their Table 4): selection, extension, rename and set operations keep the grain; grouping gives the grouping columns as grain; equi-join has an exact formula (Theorem 7.2) under an independence hypothesis; cross/theta join gives the product of grains. **Projection that drops a grain component has no rule and is flagged**: it breaks grain uniqueness and produces duplicates.
- **Grain lift** (section 8): each operation is mapped to its grain-level meaning, "discarding all payload attributes". It composes, so an n-step pipeline is n independent checks.
- **CalcG** (section 9): computes the output grain from the schema alone and compares it with the declared target.
- **Error classification** (Proposition 10.1): computed grain C against reference grain D gives exactly one of four cases: equal (correct), C finer (duplication), C coarser (detail lost), incomparable (re-graining).
- **Where errors are caught**: fan traps and dropped grain fields are decided at the vertex that creates them. Wrong-grain aggregation is decided only where a declaration stands, so declarations at intermediate vertices matter.
- **Scope, in their words** (section 10.5): three layers. (1) grain, data-independent; (2) behavioral class, compile time; (3) domain correctness, including "specific aggregation logic", which "require[s] data-level verification and [is] outside the scope of this paper". Chasm traps are a data-instance failure the theory does not model.
- **Lean 4** (section 11 and repo): an *abstract axiomatization*. Data types and grain are opaque, with assumed properties as type-class fields. Paper: 46 modules, 356 theorems, 55 axioms, no `sorry`. Repo README (newer): 51 modules, 449 theorems, 58 axioms. A concrete finite model (a three-attribute schema) checks the axioms by decision procedure, and **it refuted two of the axioms**, which were then removed. Two hypotheses about recursive types remain assumed. The Lean, the Agda and the test harness were written by LLMs (Claude models) under the author's direction, commit by commit.
- **Testing against the engine**: the join theorem was property-tested against PostgreSQL on 22,303 configurations with no violations, plus 100 worked examples.

## Similar

1. Type-level, no rows seen.
2. A tag on the table type that each operation rewrites mechanically, ending in "computed = declared".
3. Their grain is our key type `K`; their isomorphism G ≅ R is our "the table is a function of its keys".
4. Their flagged projection is Jane's "quietly dropping `tx_id`" example.
5. Data-dependent facts are declared and enforced or recorded elsewhere.
6. Lean 4 with Mathlib.

## Different

1. **They type keys and explicitly discard values. We type values.** Confirmed on the full text: the grain lift discards payload, the grouping rule is the same for every aggregate function, and whether an aggregate's *value* is right is named "the summarizability question" and left out. The sum and the mean of TPM both pass their check.
2. **They name our half as future work, with a different mechanism.** Section 13, third item: "lifting summarizability theory onto the grain lattice. Every aggregation function tolerates a region of the lattice in which it may be safely computed; a declared admissible sub-lattice per aggregate would let CalcG check each aggregation vertex against it, the fan trap and the average of averages becoming the two boundary violations of one declaration." That is a *declared rule per aggregate function*. Ours *derives* the verdict from a formula for what the value means. This is the rule-table versus formulas question from the thread, now with a concrete rival design.
3. **Decidable vs. proved.** Their check is a comparison of field sets. Ours is an equation between functions that needs a proof.
4. **Abstract vs. concrete.** Their Lean reasons about an opaque universe of types under ~55 axioms. Our demo defines `share`, `txTPM` and `geneTPM` concretely over a finite molecule set and uses no axioms beyond Lean's standard three.
5. **Key calculus.** They have a full one. Our demo has one key-changing operation.
6. **Duplication.** They need grain uniqueness as a "load-bearing" hypothesis: if a fan trap upstream violates it, "SUM and COUNT are inflated ... even when ... the grain check passes". In our scheme the inflated sum should have a different meaning, so the final equation should fail. Reasoned, not compiled.
7. **Domain.** Business warehousing. No scientific quantities, ID releases, estimates, or leakage.

## Ideas worth borrowing

1. **Two layers in the tag.** A cheap decidable key check (their rules for `K`) first, the meaning proof second.
2. **The four-way failure classification**, so a failed check comes with a reason.
3. **Decide errors where they originate.** Checks at intermediate steps, and their observation that a later compensating step can hide an earlier error from an end-only check.
4. **A concrete finite model to test axioms.** Their model caught two false axioms that the proofs alone could not. Our tool statements ("does what it says on the tin") will be axioms of the same kind.
5. **Property-based testing of each operation rule against the real engine** (Polars for us).
6. **Projection has no rule**: treat a key-dropping projection as an error, not as a coarsening.
7. **Grain of lists, sums and recursive types** by recursion on the type expression: one concrete use of inductive structure.
8. **Behavioral classes** (entity, event, versioned, snapshot) may fit longitudinal clinical data and the temporal leakage rule.

## Where this leaves the novelty question

- The key half is prior art, with a mature calculus and public Lean code. Cite and reuse.
- The value-meaning half is absent from this paper by its own statement, and is listed there as future work to be done by declaration.
- The older prior art for the value half is **summarizability** (Lenz and Shoshani 1997, cited by the paper as [30]; also their [23]). The paper describes it as formalizing "when aggregation is correct across grain levels via disjointness, completeness, and type compatibility". Disjointness and completeness match the two assumptions our theorem needed (each molecule matches one transcript; every transcript has a gene). I have not read Lenz and Shoshani itself.

## What I could not verify

- The appendices (proofs, Remark C.1 on the independence hypothesis).
- Sections 1 to 6 word for word; I rely on the earlier summary plus text searches there.
- That the repository builds, and the theorem and axiom counts. I searched the main proof folder for `sorry` and found none; the older `lean4-formalization` and `type-system-encodings` folders do contain `sorry`.
- The companion paper beyond a summary.
- Lenz and Shoshani's actual conditions, and whether later OLAP work already derives aggregate validity from a meaning for the measure.
- Whether our final equation catches a fan trap (reasoned, not compiled).

## Addendum: summarizability read (Dec 12 2026, about 30 minutes, not the full two hours)

What was read (through a summarizing fetch tool, not the raw text):
- Simon, Amann, Liu, Gançarski, *Controlling the Correctness of Aggregation Operations During Sessions of Interactive Analytic Queries* (arXiv 2111.13927, 2021; later ACM, doi 10.1145/3575812).
- Lenz and Thalheim, *A Formal Framework of Aggregation for the OLAP-OLTP Model* (J. UCS 15(1), 2009).
- Two searches for mechanized or meaning-derived treatments of aggregation correctness.

Findings:
- Both papers make aggregation validity mostly **declared**. Simon et al.: per measure, the designer gives a minimal determining set of dimensions and, per aggregate function, a set of forbidden dimensions, with defaults; propagation rules then carry these properties to query results. Lenz and Thalheim: a "specification frame" lists the permitted aggregation functions, domain properties and modelling assumptions; roll-up "must be based on disjointness and completeness modelling assumptions"; the average is handled as a quotient of two sums.
- Neither derives validity from a formal definition of what the measure denotes, and neither is mechanized.
- The searches found no proof-assistant treatment of aggregation correctness other than Grain Theory itself.

Reading: the conditions our theorem needs (disjointness, completeness) are standard and should be credited to this literature. Deriving the verdict from a formula for the measure's meaning, with a machine-checked proof, was not found. That is "not found in a short search", not "does not exist".

Not read: Lenz and Shoshani 1997 itself; the survey and constraint-based papers cited by Simon et al.; statistical-metadata standards; unit and dimension type systems.

## Addendum 2: rest of the prior-art check on the value-meaning half (Dec 13 2026)

All read through a summarizing fetch tool, not as raw text. Together with the first addendum this is roughly an hour and a half of searching and reading.

### Gelsema, *The Logic of Aggregated Data* (Acta Cybernetica 24(2), 2019, pp. 211-248; Statistics Netherlands). The closest neighbor found.
- A **typed formal language for aggregated statistical data**, with dependent types. Object types are sets of "objects (or entities) of statistical interest"; a **variable is a function** `v : p → x` (e.g. turnover of a business).
- **Aggregation** is `α(v, w)`: sum `v` over the fibres of a classification map `w` (requires `v` to land in a monoid and `w` to have finite fibres). This is our `sumAlong`.
- **Laws**, proved sound against a sets-and-functions semantics:
  - two-stroke aggregation `α(v, u∘w) = α(α(v, w), u)`: aggregating through a chain of classifications equals aggregating along the composed map;
  - monoid homomorphisms commute with aggregation, `u∘α(v, w) = α(u∘v, w)`;
  - aggregation distributes over products; a cancellation law when `w` is injective.
- Ill-formed derivations are blocked by typing and side conditions.
- **Not there** (in what the summary showed): mechanization (the paper says a rewriting system is being investigated and decidability is open); ratios; an explicit average-of-averages result; pipelines extracted from code; scientific quantities; releases of ID systems.
- **Consequence for us.** Our sum theorem looks like an instance of his two laws: molecules counted per transcript, then per gene, is two-stroke aggregation along `geneOf ∘ txOf`; scaling by 10^6 / (number of molecules) is a homomorphism that commutes with it. So "a table is a function from objects to values, and aggregation is a sum along a classification map, with equational laws" is **prior art**, stated cleanly in 2019. I have not checked the instance claim against the paper's exact definitions. An earlier 2012 article by the same author is cited there and unread.

### Lenz and Shoshani, *Summarizability in OLAP and Statistical Data Bases* (SSDBM 1997)
- Three conditions: **disjointness** ("the category attributes must form disjoint subsets over the individuals/objects"), **completeness** (every individual is assigned to some category), **type compatibility** (of the category attribute, the summary attribute and the statistical function).
- Measure types: flow, stock, value-per-unit, with a table of which functions are allowed. "Value-per-unit is not summarizable under 'sum'"; min, max and avg are listed as allowed for all three types.
- Sufficiency is argued informally; a formal proof is listed as future work.
- **Two observations, my reading.** (1) TPM is a per-million share, which their table would most naturally class as value-per-unit, where sum is "not ok". Yet summing TPM over a gene's transcripts within one sample is correct, because the denominator is shared. A declared type table is too coarse here, and the meaning formula is not. (2) Their table asks whether a function is meaningful for a measure type, which is a different question from ours ("does this pipeline's output equal the declared quantity?"). Under their table the average is allowed. I am not certain how they would classify TPM.

### Hyde and Fremlin, *Measures in SQL* (SIGMOD Companion 2024)
- A measure is a column defined by a formula and evaluated in a context (a predicate over the dimensions). Coarser-grain values come from re-evaluating the formula, not from re-aggregating children. Additivity is encoded by the author in the formula. Formal semantics is listed as future work. Implemented in Apache Calcite.
- Relevance: an industrial version of "the measure carries its own definition", without proofs.

### Not read
Gelsema's 2012 article; Horner, Song and Chen, *An analysis of additivity in OLAP systems* (2004); the constraint-based summarizability papers; statistical metadata standards (GSIM, SDMX); unit-of-measure type systems (from memory these check dimensional consistency, not aggregation, but I did not look).

### Where this leaves the novelty question (revised)
- **Keys:** Grain Theory (mechanized in Lean 4).
- **Values as functions with aggregation laws:** Gelsema 2019 (on paper, not mechanized), on top of the summarizability literature.
- **Not found:** a machine-checked system that derives, for a recorded analysis pipeline over scientific data, that its output equals a declared quantity; meanings tied to data-source releases; a library of known-wrong results.
- So the contribution is the combination and the mechanization applied to scientific pipelines, not the mathematics of aggregation. A pitch should say that.
