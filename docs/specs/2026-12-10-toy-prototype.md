# Epiform toy prototype
Status: approved (2026-12-13, by Jane)

*Started December 10, 2026 from the "Map Maceratus prototype architecture" thread. Source of decisions: `docs/vision.md` §5.9 (Dec 10). A consistency review on Dec 11 is kept in the private working notes (not in this repository).*

***Revised December 12-13, 2026 (pivot, from the "Design Lean schemas for scientific datasets" thread).** Jane: drop the leakage demo from the prototype and expand the tx2gene demo around "meaning as function signatures", so that one framework catches a release mismatch and a wrong aggregation, and Lean proves that the sum is the right aggregation. Leakage is deferred, not abandoned (see "Deferred"). Compiled Lean sketches for the new parts are in `lean-sketches/meaning-tags/Meaning/` (`Basic.lean`, `Gtf.lean`, `Spike.lean`). Prior-art notes: `docs/prior-art/grain-theory-comparison.md`. Properties M1-M9 below were worded from that thread and approved by Jane on Dec 12-13; M10 is a long-term goal. The Dec 11 review's leakage items are deferred with the leakage demo.*

## Goal
A small, runnable Epiform that shows, on **one demo**, the whole path from a user's Polars notebook to a Lean verdict and a certificate. The demo is transcript-level TPM to gene-level TPM with real GENCODE annotation files.
1. **One framework, two kinds of error.** Each table's Lean type records its keys and what its values *mean*. With that in place:
   - a **release mismatch** (GENCODE 38 quantifications with a tx2gene map from GENCODE 19) is rejected, and
   - a **wrong aggregation** (the mean of a gene's transcript TPMs) is rejected, while the **sum is proved correct**.

   Jane (Dec 12), on how to describe this: "the simpler checks fall out of the same framework that we already need for the deeper ones without needing their own extra bits added on top of it." It should not be described as every check needing the full framework.
2. The wrappers and the Lean code **use the KB's information about the datasets** (ID systems, releases, checksums, and now what each table's values mean).
3. **Core and study-local information are kept separate** (core release graph vs study and run graphs; Lean core vs generated study file).
4. *(Optional)* importing study outputs into another study. Deferred; not required for done.

## Done-condition
Jane (Dec 10): "a scripted sequence of steps would be fine." Jane (Dec 12): bad twins in scope are the mean and the release mismatch; the others are "nice-to-haves to tackle if time allows".

**Required**
- [ ] A scripted sequence of steps runs from a clean checkout.
- [ ] `core/v1` is seeded with the GENCODE 19 and 38 transcript/gene ID systems, their Lean types, and the meanings of the GTF and of a transcript-level TPM table.
- [ ] Real GENCODE GTF files are downloaded at run time and identified by checksum. The tx2gene map is **derived from the GTF inside the recorded run** (filter to transcript rows, keep the gene), so it gets its release from the file and not from a label.
- [ ] A study directory's notebook runs under `ef.start()` / `finish()`, writes a staging record, and the run is integrated into the study graph.
- [ ] The generator writes the generated Lean file `Study_<id>.lean` (plus the separate proof file, P12).
- [ ] **Good pipeline** (same release, lookup join, group by gene, sum): builds, and the output is certified as gene-level TPM.
- [ ] **Bad twin 1, release mismatch** (38 quant, 19 GTF): fails at the join; the error names both releases.
- [ ] **Bad twin 2, the mean**: not certified as gene-level TPM, and the report gives a **theorem-backed reason** from a small library of known-wrong results (decided by Jane, Dec 12), not just "no proof found".
- [ ] The certificate lists what was **proved**, what was **checked at run time** (mapping is functional, coverage) and what was **assumed** (load guarantees, file identification tier).
- [ ] *(confirmed by Jane, Dec 10)* This also demonstrates goals 2 and 3.

**Nice-to-haves (Jane, Dec 12; not required for done). M10's conditional certificate (case A9) is last on this list.**
- [ ] Summing log-transformed TPMs is not certified.
- [ ] Dropped transcripts (reworded Dec 13 after Jane's comment). Jane: GENCODE gives non-coding transcripts gene IDs too, so "we can view restricting to protein-coding genes as a separate step". Restricting to whole genes keeps the remaining genes certified; a step that removes some transcripts of a kept gene leaves that gene uncertified. Jane wants this decided **in Lean from assumptions** ("the transcript column ... only contains valid transcript ids from release R" and "the [GTF] file has a row for every valid transcript id from release R"), not by a check that looks at the data. *(Proposed mechanism, uncompiled: with those two load guarantees, coverage of the unfiltered map holds by typing; a recorded filter restricts the key type, and Lean decides whether whole genes or parts of genes were removed.)*
- [ ] A projection that drops a key column without aggregating is rejected (M8, case A8). Jane (Dec 12): "This would be a nice bad twin to have." *(Nice-to-have, confirmed by Jane.)*
- [ ] Estimate flag: Salmon-style values are marked as estimates; `log1p` is accepted as error-safe and plain `log` raises a persistent warning. Jane (Dec 12): "I'd be okay with log1p being a single primitive." *(Nice-to-have, confirmed by Jane, Dec 13.)*

## Non-goals
- pandas, R, SQL, shell pipelines; Polars `LazyFrame` (eager `DataFrame` only).
- DataLad, a vector store, a UI, a REST/orchestration layer.
- Study-to-study imports and graduation into core.
- Sensitive / controlled-access data.
- **Leakage of any kind, model fitting, metrics and splits** (deferred with the leakage demo). Out-of-time validation, multiple testing, temporal leakage.
- **Parsing in Lean.** Jane (Dec 12): "I would prefer to avoid having to formalize the whole parsing process in Lean if we can avoid it." Trust starts at a load step with a stated guarantee.
- **The name-versus-referent distinction for IDs.** Jane (Dec 12): an ID together with its release is treated as its own transcript; "we may need to be more persnickety ... in future problems that involve knowing that multiple ids can refer to the same referent."
- Running Salmon. Quantification values are synthetic; only the IDs and annotation are real.
- A general library of meanings. Only what this demo needs.
- Preventing deliberate cheating (the threat model is accidents and oversights).

## Key ideas and decisions
*(Summarized from vision §5.9 and, for the pivot, from the Dec 9-13 thread. Jane's wording kept where it was given.)*

**Meaning as function signatures (pivot)**
- Jane (Dec 9): "Knowing that a column is a float tells us very little... The full context comes not just from the type of the tpm column, but from the function signature as a whole." A lot of context is "only useful if [it is] either constant ... or specified by a separate column".
- Jane (Dec 12): TPM has an implicit formula, "TPM = 10^6 * |{tx | tx belongs to sample1 and tx matches tx2}| / |{tx | tx belongs to sample1}|", and at gene level "only the sum fits this".
- **Table type (agreed, "Version B").** `Table K V den`: key type `K`, value type `V`, and a meaning `den : K → V` carried as a tag on the type. The table holds no data, only a reference. Each operation computes the new tag. A result is certified by proving one equation: the computed meaning equals the declared goal meaning.
- **The world the meanings talk about is abstract.** Per sample, a finite set of molecules that Lean never sees; per release, which transcript a molecule is a copy of, and which gene a transcript belongs to.
- **The GTF.** Jane (Dec 12): before filtering, "the domain ... looks like a disjoint union of the set of genes, the set of transcripts, and the set of exons"; filtering to transcripts "would amount to restricting the domain". In Lean: an inductive key type with one case per feature kind, and attributes whose type depends on the case. The GTF's meaning is what the release itself asserts; the tx-to-gene map is *defined* from it.
- **Derived over declared.** Jane (Dec 12): "something that can be derived is more trustworthy, less error-prone, and requires less maintenance than something which must be declared"; declared rules may serve "as a backup".
- **Known-wrong results (decided, Jane, Dec 12).** "I like the idea of a small library of known-wrong results. This will help us avoid escalating proof-finding to an LLM in instances where the proof can't be found because it simply isn't true." Longer term, when an LLM is needed and is struggling to prove a pipeline correct, "it can switch gears and try to prove that it is not correct. This is what a mathematician would do. The proofs of wrongness it generates could later be used to feed into the small library until it becomes a big library." *The prototype holds the library and its first entry or two; the LLM loop is not in the prototype (split confirmed by Jane, Dec 12).*
- **Estimates.** Jane: a phantom flag, mirrored in the KG. Error safety is a property of the operation (how far the output can move when the input moves a little). `log1p` is one primitive.
- **Why this demo.** Jane (Dec 12): "a single example that shows how a single unified [principle] ... can catch two different types of methodological errors ... will be more impressive than two fairly different strategies applied to two different problems".

**Unchanged from before the pivot**
- KG: RDF in Oxigraph (pyoxigraph). Named graphs `core/vN` (immutable, paired with a Lean core commit), `study/S`, `run/R`, `local/<machine>`.
- Lean owns axiom content; the KG owns facts about axioms and Lean's inputs; hash mismatch fails unless manually overridden.
- Runs: session-style `ef.start()` / `finish()`; events appended to a JSON-LD staging file (one named graph); unfinished runs can't be integrated; content-addressed node IDs; dead branches kept, manual prune recorded with a reason.
- Wrappers: OO facade over a typed functional core; explicit coverage of the demo operations; `__getattr__` fallback wraps results and marks them uncovered; dunders may raise.
- Expressions: Polars' own expressions are templatized (column names → variables).
- A generator writes the study's generated Lean file `Study_<id>.lean` (pipeline as a definition, sliced to the certified outputs' ancestors); a separate proof file proves its goals (P12); the user chooses generate-only or generate+validate.
- Monorepo; Python organized by kind of object with parallel Lean/KB trees, a kind manifest, CI completeness check and `new-kind` scaffold; Lean depends on Mathlib.
- Study directory: `study.toml` (source of study rules), `notebooks/`, `staging/`, `lean/`, `.epiform/`.
- Demo data: GENCODE downloaded at run time; tx2gene derivation recorded.

## Properties
*Three groups: meaning (new, proposed), IDs and mappings, and recording/generation. Numbers P1-P12 are kept stable because the example cases cite them. P13-P19 are in "Deferred".*

### Meaning properties (M1-M9 approved by Jane; M10 long-term)
*Terms: a table's **meaning** is the function from its keys to what each value stands for. The **goal meaning** is the meaning the study declares for an output. A **load guarantee** is the KB's statement of what a loaded file's values mean.*
- **M1 (every certified table has a meaning; approved by Jane, Dec 13).** For any table that reaches a certified output, its Lean type states its key type, its value type and its meaning. A loaded table gets these from the KB entry for the identified file. Nothing is certified from a table without them.
- **M2 (operations compute the meaning; reworded and approved by Jane, Dec 13).** For any covered operation, the generated Lean calls the matching core operation, and Lean's type checker works out the result's keys, value type and meaning from the inputs. No proof is written for the step itself. The only proof is the final equation (M3). An uncovered operation yields a table with no meaning, so nothing downstream of it can be certified as having one. *(This is the catch-all, restated for meanings: a missing rule can cause a refusal, never a false certificate.)*
- **M3 (certification is one equation; approved by Jane, Dec 13).** An output is certified as having its goal meaning if and only if the proof file proves "computed meaning = goal meaning" without new axioms (P12). The certificate names the theorem used. *(Amended 2026-12-17: "equal" means agreement on the rows the table has; see Amendments.)*
- **M4 (the sum is right; approved by Jane, Dec 13).** For any release r, a transcript-level TPM table of release r, looked up against the tx-to-gene map of release r and summed by gene, is certified as gene-level TPM. The proof may rely only on: the load guarantees, and the run-time facts that the map is functional (P2) and covers the table's transcripts (P3).
- **M5 (the mean is contingent, with a reason; approved by Jane, Dec 13; verdict word amended Dec 19).** The same pipeline with the mean in place of the sum is never certified as gene-level TPM, and the report cites a known-wrong theorem from the core library. *(Lean sketch `mean_correct_iff`: the mean equals gene TPM exactly when the gene has one transcript or its TPM is zero.)*
- **M6 (release by derivation; approved by Jane, Dec 13).** A table derived from a file inherits the file's release through the operations, with no user label. Joining tables whose key types carry different releases is rejected (this is P1, reached without declaring the map's release).
- **M7 (trust boundary is visible; approved by Jane, Dec 13).** Every load guarantee used in a proof appears on the certificate as an assumption, with the file's identification tier. No parsing is modeled in Lean.
- **M8 (keys are not dropped silently; accepted by Jane, Dec 12).** Jane (Dec 9): "An operation that quietly drops the tx_id column makes the tpm column useless." A projection that drops a key column, with no aggregation, is rejected.
- **M9 (four verdicts; accepted by Jane, Dec 12; amended Dec 19).** For any goal equation, the verdict is exactly one of: **certified** (the equation is proved); **contingent** (it is proved that the equation does not follow from the stated assumptions: it holds for some data and fails for other data, so it cannot be proved without more information about the data; where a known-wrong theorem gives the condition under which it holds, the condition is reported); **falsified** (the claim is shown to be false); or **undetermined** (none of these was found). "Undetermined" is never reported as "wrong", and "contingent" and "falsified" are never reported as merely "no proof found". A generated file that does not type-check (a release mismatch) is a failure, not a verdict on a goal. *(This mirrors the existing distinction between unsupported and falsified results.)*
- **M10 (wrong in general, harmless here; Jane, Dec 12).** A known-wrong result may be a *characterization* ("equal exactly when C"). When one applies and its condition C is checked at run time and holds for this dataset, the output is certified with C listed as a checked fact, and a persistent warning recommends the generally correct operation. When C is checked and does not hold, the verdict is falsified. Jane's target message: "We recommend that you use a sum for this kind of thing, but we won't stop you because it doesn't actually matter in this particular case because each gene in your dataset only has one transcript or has 0 tpm." A known-wrong result that is only a counterexample gives the verdict contingent, with no condition stated. *(Jane, Dec 13: a long-term goal. Kept as the lowest-priority nice-to-have, for reference; not expected in the prototype.)*

### ID and mapping properties
*Here a "join used as a mapping" is a join that attaches gene IDs to transcript rows through a tx2gene table, and "type" means the ID type recorded in the KB (ID system + release).*
- **P1 (typed joins).** For any two frames and any join on `df1.x == df2.y`, the generated Lean type-checks the join **if and only if** `type(x) = type(y)` in the ID-type system (a type is an ID system plus a release; the ID system states which entity type it identifies). No false pass, no false alarm.
- **P2 (functional mapping).** For any join used as a mapping, if some value of `df2.y` maps to more than one output, Epiform reports a failure. Otherwise it records "functional on `y`" as a checked fact on the certificate. *(Amended Dec 20: for a file identified as a trusted source, this is established once, when the source is added to core, and carried by the checksum; see Amendments.)*
- **P3 (coverage).** For any join used as a mapping, if some distinct value of `df1.x` is missing from `df2.y`, Epiform reports it with the count. Otherwise it records full coverage as a checked fact. **Decided (Jane, Dec 13; supersedes the Dec 10 "persistent warning"):** if any are missing, the output that depends on the mapping is **uncertified**, because the sum theorem (M4) depends on coverage. *(Amended Dec 20: membership of a declared ID set is checked when the meaning is attached, and a failure is an error at load; see Amendments.)*
- **Intent (Decided, Jane: "both"):** a join is known to be a mapping from the KB (a table declared as a function between ID types) **and** from the API (a `map_ids` method).
- **P7 (file identification).** When a data file is loaded, Epiform identifies which release it is through tiered identification (vision doc; not the same as the done-condition tiers). Identification tier 1 matches only on an exact checksum; a file whose checksum matches nothing falls through to identification tier 2 (canonical checksum), not to failure.
- **P8 (versioned IDs; reworded per Jane).** For ID systems whose format carries a version (e.g. GENCODE/Ensembl `.N`), values without one are rejected at load. For systems without in-ID versions, the release must be established by identifying the file. *(Wording confirmed by Jane, Dec 10.)*
- **P20 (a declared table is a function on its declared rows; Jane, Dec 20).** When a meaning is attached to a loaded table, no key appears twice. When the meaning claims completeness, the rows are the whole product of the key sets, where a set that core does not enumerate (the study's samples) is taken to be the values that appear. A failure of either is an error at load.
- **P9 (operations on ID columns; Jane, Dec 10).** Every operation applied to an ID column falls into one of four cases. (a) **Pass-through**: rename, select and filter keep the column's ID type. (b) **Aggregations** (e.g. `n_unique`, `count`): allowed; the result is not an ID. (c) **Predicates and orderings** (`is_in`, `==`, sort): allowed; the result is never a key. (d) **Anything else** (string slicing, arithmetic, case changes...) must be a **declared ID-to-ID mapping** that names the entity type its output identifies (e.g. sample → patient by barcode prefix); an undeclared operation of this kind **fails**. A call the wrappers don't cover also fails on an ID column, because it can't be classified. A user-declared mapping adds an entry to the certificate's assumption list and warns that it cannot be formally verified. **The release follows the type through every mapping** (for ID systems that have releases); user-declared mappings may not cross releases. Trusted, well-defined cross-release mappings published by the source (e.g. GENCODE/Ensembl) may be recorded in core and used. Consequence: the bad2 twin (strip `.N` on both sides, then join) fails either way: undeclared, the strip fails; declared, the two sides keep GENCODE 19 and GENCODE 38 types and the join fails like test #1. *Open (review, Dec 11): which case covers an ID column used as a grouping key (`over("patient_id")`, `group_by`) or as a join key; how a mapping is declared in the API; and whether these failures are raised by the wrappers at call time or by Lean.*

### Recording and generation properties
*Terms: the **record** is the graph a run writes (one node per operation result, with edges from each result to the inputs it depends on). A **covered** operation is one the wrappers have an explicit rule for; anything else is **uncovered**. These properties are about the record and the generated Lean, for the demo.*
- **P4 (merge agreement).** For any two record graphs, the Python merge and the Lean merge give the same graph (differential test). The Lean proof of the merge laws comes separately. *(Deferred past the prototype, Dec 20; see Amendments.)*
- **P5 (refactoring invariance).** For any pipeline, splitting it into helper functions or cells leaves the record unchanged. *Not yet established* (Jane): this is a test the design must pass. It constrains content-addressed IDs, which must not depend on cell boundaries or line numbers.
- **P6 (rerun idempotence).** Re-running an unchanged cell adds nothing to the record.
- **P10 (catch-all).** Suppose the notebook calls a method on a wrapped object for which the wrappers have no explicit rule (an *uncovered call*, reached through the `__getattr__` fallback). Then the record states that **every result of that call depends on every row and column of every wrapped object passed to it** (including the object the method was called on). In the leakage demo, Lean must therefore treat the call as mixing all rows, test rows included: a missing rule can cause a false alarm, never a false pass (P19). On an ID column, P9 makes such a call fail.
- **P11 (escapes).** A value that left the wrappers (e.g. through `to_numpy()` outside a wrapped estimator) is never certifiable as a research output, because nothing after the escape is in the record.
- **P12 (deterministic generation).** Two Lean files per study (Jane): a **generated** file (facts, pipeline definition, goal statements), byte-identical for the same KG snapshot, and a **proof** file (rule-generated or LLM-written, labeled) that imports it and proves the named goals without changing their statements and without new axioms. **Decided (Jane, Dec 10):** CI checks that the proof file's goal statements hash-match the generated file's and that it adds no axioms.
- **Slicing vs test-set reuse (decided, Jane, Dec 10).** Only the *pipeline definition* is sliced to the certified outputs' ancestors. Summary facts about the *whole* run graph, dead branches included (e.g. how many times the test set was evaluated), are computed over everything and passed to Lean as study facts, so rules about test-set reuse can still see them.

## Example cases
*The first real problem is I1. AUC and other metrics play no part.*

**ID cases (real GENCODE IDs, synthetic quant values)**

| # | Input | Expected | Properties |
|---|---|---|---|
| I1 | **Test #1 (first contact with reality):** GENCODE 38 quant-style table joined to a tx2gene map derived from GENCODE 19 | Generated Lean fails to type-check at the join; error names both types (GENCODE 19 vs 38) | P1, P7, P8 |
| I2 | Same table with a tx2gene map derived from GENCODE 38 | Builds; certificate lists file identification (tier) and checked facts (functional, coverage) | P1, P2, P3, P16 |
| I3 | Bad2 twin: strip `.N` from the transcript ID column, then join | Fails when the stripping is called: an undeclared operation on an ID column. *(Dec 20: the declared-mapping branch waits until a mapping can be declared.)* | P9 |
| I4 | A table declared as release 38 quantifications that contains IDs absent from release 38 | Error when the meaning is attached; the error gives the count. A table with a missing or repeated (sample, transcript) pair is an error in the same place. *(Reworded Dec 20.)* | P3, P20 |
| I5 | An annotation file in which one transcript has two genes, offered as a trusted source | Refused when it is validated for core: the map is not functional. *(Reworded Dec 20.)* | P2 |
| I6 | A GENCODE file with versions stripped before load | Rejected at load | P8 |

**Meaning cases (real GENCODE GTF and IDs, synthetic quant values)**

| # | Pipeline | Expected | Properties |
|---|---|---|---|
| A1 | GTF 38 → filter to transcripts → tx2gene; quant 38 lookup-joined to it; group by gene, **sum** | Builds; output certified as gene-level TPM; certificate shows the theorem, the checked facts (functional, coverage) and the load guarantees | M1-M4, M6, M7, P2, P3 |
| A2 | As A1 with the **mean** | Contingent: not certified as gene-level TPM; the report cites the known-wrong theorem and its condition | M5, M9 |
| A3 | As A1 with GTF **19** | Fails at the join, naming releases 19 and 38 (same verdict as I1, with the map derived in the run) | M6, P1 |
| A4 *(nice-to-have)* | `log1p` of TPM, then sum by gene | Not certified as (a function of) gene-level TPM | M3 |
| A5 *(nice-to-have)* | Restrict to protein-coding **genes** (a filter on a gene property), before or after the join | Certified for the remaining genes, with no data check | M3, M4 |
| A6 *(nice-to-have)* | Filter **transcripts** by a transcript property (e.g. transcript type) before the join, so some transcripts of a kept gene are removed | Not certified as gene-level TPM for the affected genes; decided in Lean from the recorded filter | M3, M4 |
| A7 *(nice-to-have)* | Estimate-flagged TPM through `log1p` vs plain `log` | `log1p` accepted; `log` gives a persistent warning | estimate flag |
| A9 *(lowest-priority nice-to-have; long-term)* | As A2 (the mean), on an input restricted to single-transcript genes | Certified with the condition as a checked fact, plus a persistent warning recommending the sum | M10 |
| A8 *(nice-to-have)* | Select `sample, tpm` from the transcript table, dropping `tx_id` | Rejected | M8 |

Plus the record-level properties (P5, P6, P11, P12; P4 is deferred), which are tested on the runs above rather than as separate cases.

## Load-bearing parts
*Where the subtle logic will live; read these closely.*
1. **The Lean meaning core.** `Table`, the operations and their computed tags, the definitions of TPM and gene TPM, and the sum theorem. Sketches compile (`Spike.lean`), but they are sketches: the filter is specific to the GTF, and tables are total functions.
2. **Recorded run → Lean** (generator). Each recorded Polars step must map to exactly one core operation, and the goal equation must be stated without help from the proof file. Untested.
3. **Choosing the closing theorem** (proof file). In the sketch the theorem was named by hand. See open questions.
4. **Load guarantees in the KB.** What a file's values mean is an axiom about the world. A wrong one certifies wrong results. Grain Theory's authors found two false axioms by checking theirs against a small concrete model; the same check applies here.
5. **The Polars → Lean semantic contract.** Each covered op's Lean definition must mean what Polars does (inner vs left join, null keys, duplicate keys, `group_by` on nulls).
6. **Content-addressed node IDs** (engine): canonical hashing of op + params + input IDs, independent of cells and line numbers (P5, P6).
7. **The ID type system** (KB + Lean): types carry ID system + release; the op classes; identification tiers at load (P1, P7-P9).
8. **Certificate labeling** (verify): keeping proved, checked-at-run-time and assumed facts apart (M7).

## Prior art
*Checked Dec 10 (`docs/prior-art/prior-art-lean-formal.md`) and Dec 12-13 (`docs/prior-art/grain-theory-comparison.md`).*
- **Grain Theory** (Karayannidis, arXiv 2601.00995; Lean 4 code at `github.com/nkarag/grain-theory-artifacts`, MIT). Types a table by its grain (our key type) with a decidable rule per relational operation, and explicitly discards the values. Whether an aggregate's value is right is left out and listed as future work, to be handled by a *declared* safe region per aggregate function. The key half of this spec's idea is theirs and should be cited and, where practical, reused.
- **Summarizability** (Lenz and Shoshani 1997; Lenz and Thalheim 2009; Simon et al. 2021; all read in summary). States when an aggregation is valid through disjointness, completeness and the type of the measure. In what was read, validity is declared, not derived from what the measure denotes, and nothing is machine-checked. The two conditions M4 relies on (P2, P3) are this literature's.
- **Gelsema, *The Logic of Aggregated Data*** (Acta Cybernetica, 2019; Statistics Netherlands). A typed language in which a variable is a function from objects to values and aggregation is a sum along a classification map, with equational laws (aggregating through a chain equals aggregating along the composed map; homomorphisms commute with aggregation), sound for a sets-and-functions semantics. Not mechanized; no pipelines from code; no scientific quantities or releases. The sum theorem behind M4 appears to be an instance of its laws. **The mathematics of M4 is therefore prior art**; what was not found is a machine-checked system applying it to recorded scientific pipelines, with meanings tied to data releases and a known-wrong library.
- Lenz and Shoshani 1997 (now read in summary): disjointness, completeness, type compatibility; sufficiency argued informally. Its declared measure-type table lists sum as not allowed for value-per-unit measures, which is where a derived meaning does better for TPM (reading, not certain).
- For ID typing: tximeta and GA4GH seqcol identify transcriptome releases by digest; Bioconductor `Seqinfo` raises run-time errors on mixed builds.
- No system was found that turns a recorded run into a proof-assistant file.
- Prior-art check on the value-meaning half: done to about an hour and a half across Dec 12-13 (see both addenda in `docs/prior-art/grain-theory-comparison.md`). Unread: Gelsema's 2012 article, GSIM/SDMX, unit-of-measure type systems.

## Open questions
1. *(Decided Dec 12: bad twin 2 fails with a theorem-backed reason; known-wrong results may be counterexamples or characterizations, and the system tells them apart; see M5, M9, M10.)* M10 is long-term and the lowest-priority nice-to-have (Jane, Dec 13). *Parked with it:* what happens to conditionally certified results when a rerun fails the condition.
2. *(Decided Dec 12: M8 accepted; case A8 is a nice-to-have.)*
3. *(Decided by Jane, Dec 13.)* "For now, let's assume an LLM will write the final proof. Later we can try to make some custom tactics to reduce the reliance on LLMs, but we can keep it simple for the prototype." The proof file is labeled LLM-written and checked under P12 (goal statements hash-match the generated file; no new axioms). Jane (Dec 13): "if a previously written proof file still compiles after a new run regenerates the facts/definitions/goals lean file, we probably don't need to rerun the LLM." So proof files are saved with the study and reused while they compile; the LLM is called only when one no longer does. The LLM also chooses the known-wrong theorem for a refutation (Jane: yes).
4. *(Decided by Jane, Dec 13.)* Lean never sees the data: "My objection would be to Lean needing to see the data. I am okay with wrappers performing useful checks on the data that can later be used in Lean as long as we aren't trying to load an actual dataframe into lean." So P2 (functional) and P3 (coverage) stay as wrapper-side run-time checks whose results enter Lean as recorded facts, and they serve as evidence that the load guarantees hold. When P3 reports IDs missing from the map, the output is uncertified (Jane, Dec 13).
5. *(Direction decided by Jane, Dec 13.)* "Since we are viewing tables as tabulated functions, I would view a filter as a restriction of the function to the subset of the domain where the filter condition holds." *Open details (Claude, untested):* (a) Lean bookkeeping: either shrink the key type to a subtype, or keep the key type and carry the subset as a domain predicate on the table's type; the second also models tables that are partial functions, and is probably easier to join and sum over. (b) A condition on a *value* defines the subset through the table's meaning; that is fine for annotation values (feature kind, gene type), which is all the demo needs, but for estimated values the observed subset and the meant subset can differ. Jane (Dec 13): restrict "to the set of sample + tx pairs for which the estimated TPM is greater than 1". For that to be expressible, the recorded values need their own name in Lean, apart from the quantity they estimate; the phantom estimate flag alone does not provide one. Not needed for the prototype.
6. *(Decided by Jane, Dec 13: agreed.)* The KB stores, per file kind and release, the name of a Lean definition for its meaning; Lean owns the definition itself (same split as for axioms).
7. *(Decided by Jane, Dec 13.)* The estimate flag is a nice-to-have.
8. Should the identification tier use tximeta/seqcol digests, or its own? *(from Dec 10; Jane, Dec 13: "Let's revisit this later." Does not block the prototype, which identifies files by exact checksum.)*
9. P9's open points (ID column as grouping or join key; how a mapping is declared; failures raised by wrappers or by Lean) remain from the Dec 11 review. The pivot makes the grouping-key case concrete: `group_by` on the looked-up gene column.

### Future: verifying ID-to-ID mappings (logged Dec 10, not for the prototype)
Jane wants a more robust system later; these ideas came up and should not block the prototype:
- Classify ops on ID columns: aggregations (e.g. `n_unique`), predicates/orderings (`is_in`, `==`, sort; output is never a key), and ID-to-ID mappings that must be declared with the entity type of the output (sample, patient, batch, site...). Multi-input mappings (composite keys) are needed.
- Join rule: a value may be a join key only if equal values are known to mean the same entity (kernel of a mapping inside the target's "same entity" relation).
- Evidence for mappings from content: compare per-ID content digests across releases (tximeta / GA4GH seqcol idea, per ID). Caveat (checked Dec 10): across GRCh37→GRCh38, coordinates change for nearly everything and even versioned IDs can change meaning (RTFDC1 case); a cDNA-sequence digest, or comparing what the mapping itself says per ID, are candidates. Unmeasured how many IDs differ.
- Runtime checks on declared mappings (functional, coverage, n_unique before/after); a blocklist of known-bad mappings.

## Deferred (post-prototype): the leakage demo
*Moved here unchanged on Dec 12-13. Jane: "I do want to come back to leakage later and I especially want to explore the possible connection to the function-signature [idea]". Untested conjecture from the thread: a value whose meaning mentions other rows makes the dependence visible in the meaning, and candidate 1's cancellation is an equation between two meanings.*

**Former tiers**
- Tier 2 (leakage demo, generate): the §6.5 candidate-1 notebook (good twin and both bad twins) produces run records, and the generator writes the study Lean.
- Tier 3 (leakage demo, validate): the good twin's non-interference goal is proved; the bad twins' goals are not provable and are reported as failures.

### Deferred leakage properties (formerly tiers 2-3; Jane, Dec 10)
*Here "leak" means information from test-set patients' rows reaching anything used to train the model; "the split" is the patient-level train/test split; inputs and outputs are rows and columns of frames.*
- **P13 (verdict agrees with reality; metamorphic).** Whenever Epiform certifies "no leak", perturbing the test patients' rows and rerunning leaves the training features unchanged. Candidate 1's good twin survives the perturbation; the bad twins don't.
- **P14 (whole-expression cancellation).** A global statistic m does not count as leaking into an output if the *whole expression's value* provably does not depend on m (e.g. (x−m)−(b−m) = x−b), judged on the whole expression, not on matching pairs of ops (x/m − b/m = (x−b)/m does not cancel). Exact over the reals; the certificate states "no leak, up to float rounding".
- **P15 (splits by the rule's entity).** Disjointness is judged at the entity type named by the validation rule. `is_in(S)` vs `~is_in(S)` on the same column of the same frame, with no preprocessing in between, is disjoint by construction. A split at another ID level (e.g. sample) counts only if every entity's units land on one side: under the sample→person link, S is a union of whole fibers (all of a person's samples fall on the same side). Injectivity is not required. *(Confirmed by Jane, Dec 10.)* Otherwise the split is flagged as ambiguous unless a disjointness step is present (e.g. asserting that the training and test patient sets are disjoint; may require wrapping sets/lists).
- **P16 (evidence vs proof labels).** The certificate distinguishes facts **proved** in Lean from facts **checked at runtime** in this run (e.g. a disjointness assertion, coverage counts), and from **assumptions** (e.g. user-declared mappings).
- **P17 (aggregations by group).** An aggregation computed before the split is safe iff its groups never cross the split. Row-wise (within one row) and `over(<rule entity>)` are safe; column-wise (one group = all rows) and `over(batch)` with a batch spanning train and test leak, unless P14 applies.
- **P18 (direction).** A statistic fit on training rows and applied to test rows is fine; one computed from test rows that reaches anything used in training is a leak.
- **P19 (soundness of the catch-all).** An uncovered call (P10) on the features before the split never yields "no leak".
- *Test cases (Jane):* global-mean imputation before the split, and re-merging train and test then normalizing and re-splitting, are each their own named bad case.
- *Later list:* global-statistic row filters (e.g. drop >3 SD of the global mean) always leak and cancellation can't restore rows; shape-only paths (row count sizes an array) are not leaks (nice to have; no toy twin may rely on it); target leakage (features derived from the label), in scope long term; test-set reuse: always report the evaluation count in the certificate and warn above N = 1; study rules may set their own limit on N.

**Deferred leakage cases (formerly tiers 2-3; synthetic longitudinal data, several visits per patient)**

| # | Pipeline (before the patient split unless stated) | Expected | Properties |
|---|---|---|---|
| L1 | `candidate1_good`: global centering, then change from each patient's visit-0 baseline (`over(patient_id)`) | "No leak, up to float rounding"; survives the perturbation test | P14, P17, P13 |
| L2 | `candidate1_bad`: global centering, no baseline step | Leak reported; goal not provable | P14, P17 |
| L3 | `candidate1_bad_std`: global centering and global std scaling, then change from baseline | Leak reported (the std does not cancel) | P14 |
| L4 | Global-mean imputation before the split | Leak reported | P17 |
| L5 | Imputation mean fit on train, applied to test (good twin of L4) | No leak | P18 |
| L6 | Split, concatenate train and test back, normalize globally, re-split | Leak reported | P17, P18 |
| L7 | `mean().over(batch)` where a batch spans train and test | Leak reported | P17 |
| L8 | Sample-level split where all of each patient's samples are on one side, plus a sample→patient link | Disjoint at the Person level (checked or proved, labeled per P16) | P15, P16 |
| L9 | Sample-level split that puts one patient's samples on both sides | Flagged | P15 |
| L10 | An uncovered op on the features before the split | Never "no leak" (catch-all) | P10, P19 |

*Former open questions on leakage (Dec 10): where Epiform's leakage property differs from Urban et al.'s; how central entity-level non-interference should be; what the run-record route buys over static analysis. Prior art: Yang et al. (ASE 2022); Urban, Subotić, Drobnjaković (TASE 2024; SCP preprint 2025).*

## What I could not verify
- The Lean sketches compile (Lean 4.37.0-rc2 with Mathlib, no `sorry`, standard axioms only), but **no generated Lean exists**. Whether the generator can emit the sketch's shape from a recorded run is untested.
- The sketches model tables as total functions with exact rational values. Partial maps, floats, nulls and the estimate flag are not modeled.
- The release check in the sketch is a type equality on the key. A case where keys match and meanings differ is ruled out by design (no release-free IDs), not demonstrated.
- That every transcript row of a GENCODE GTF carries `gene_id` and `transcript_id` was not checked against the format documentation.
- GENCODE downloads were not tested from the cloud sandbox (its proxy blocks ftp.ebi.ac.uk).
- Polars' expression-introspection API in eager mode has not been checked against the current Polars release for `join` and `group_by().agg()`.
- pyoxigraph's handling of JSON-LD named graphs at load was checked only from documentation.
- Mathlib build time and CI cost are not estimated. In the sandbox, a file importing Mathlib took about a minute to check from cold.
- Prior art on the value-meaning half rests on summaries from a fetch tool, not full readings. That M4's theorem is an instance of Gelsema's laws was not checked against his exact definitions.

## Amendments
- **2026-12-14 (Jane):** the project was renamed from Maceratus to Epiform. Names and paths in this file were updated to match (`epiform` package and command, `lean/Epiform/`, `.epiform/`, document paths in this repository). No requirement changed.
- **2026-12-14 (Jane):** the import shorthand is `ef` (`import epiform as ef`), replacing `mc`. `mc.start()` and `mc.load` became `ef.start()` and `ef.load`. No requirement changed.
- **2026-12-17 (Jane):** M3 is read with domains. A table's type records which rows exist. "Computed meaning = goal meaning" means the two agree at every key the table has a row for (`Agrees dom computed goal` in the Lean core), not that the two functions are equal everywhere. Jane: "Agreement on which rows exist is fine." Consequence to keep in view: a table with no rows agrees with any goal, so a certificate reports the domain along with the meaning.
- **2026-12-18 (Jane, approved):** In the prototype, all meanings are attached in the notebook: input meanings through a meaning object (`DfMeaning`) passed to the loader, and the goal meaning through a recorded claim on the output. There is no `study.toml`; the study identifier and pinned core release are given when the run starts. Loading is by per-file-type functions (`ef.load_gtf`, `ef.load_parquet`) in place of `ef.load`. `study.toml` returns when rules whose timing matters (validation rules, test budgets) return. Where the text above mentions `study.toml`, `ef.load`, or a separate filter-to-transcripts step in case A1, read it with this amendment: `ef.load_gtf(file, features=["transcript"], keep_cols=["transcript_id", "gene_id"])` yields the transcript-to-gene table in one recorded step.
- **2026-12-18 (Jane):** joins. The record keeps the join type the user wrote. A left join is accepted in Lean only where every left key is known to be found on the right (`Table.leftJoin`); case A1 is written with a left join.
- **2026-12-19 (Jane, approved):** P12 and goals that cannot be proved. When a goal named by the generated file is not provable (case A2), the proof file leaves that goal unproved and states and proves a second theorem about it: where the output does agree with the claimed meaning, using a known-wrong theorem (M5). The rest of P12 holds unchanged: the proof file does not restate or alter any goal of the generated file, and it adds no axioms. The certificate reports the second theorem and its condition in place of a proof of the goal.
- **2026-12-19 (Jane, approved):** M3 and the theorems a certificate names. Where M3 says the certificate "names the theorem used", read: the certificate lists the labelled library theorems the proof uses. Library theorems that a certificate may cite carry a label (`meaning_theorem` or `known_wrong`, declared in the core). After the proof compiles, Lean is asked which labelled theorems it uses, following helper lemmas and stopping at a labelled theorem. The verdict is read from the shape of what was proved, and a condition is printed by Lean. Nothing is read from comments in the proof file. The list explains a verdict and does not justify it: a correct proof may use no labelled theorem. Who wrote a proof is left out of the demo's certificates.
- **2026-12-19 (Jane, approved):** verdict words. "Refuted" is retired. **Contingent** names a claim that cannot be proved without more information about the data (the mean, case A2). **Falsified** names a claim actually shown to be false. Jane: "I feel like this makes the terminology very unambiguous." M5, M9, M10 and case A2 were reworded to match; M9 now has four verdicts. Two readings in that rewording were proposed by Claude and confirmed by Jane the same day: in M10, a condition that is checked on the data and fails gives *falsified*; and a known-wrong result that is only a counterexample gives *contingent* with no condition.
- **2026-12-20 (Jane, approved):** checks move to where their facts are fixed.
  - *Trusted sources.* Jane: properties of a canonical file should be "verified before we add it as a trusted source", and then "we rely on the checksum to verify that the downloaded file still has the properties it did when we tested it initially." Adding a GTF to core validates it once (IDs unique, all versioned, one gene per transcript) and records its checksum, the number of IDs and a fingerprint of the ID set. P2 for such a file is an onboarding fact; case I5 becomes a test of onboarding.
  - *Declared meanings.* A user's claim that a column holds IDs of a release is checked when the meaning is attached (Jane: "the kind of thing that should be checked when the meaning is attached"). The declared kind and release name an ID set that core enumerates; every value must be in it (P3), no key may repeat, and a completeness claim must hold (new P20). Each failure is an error at load, so the load guarantee is written into the generated Lean only after its checks passed. This replaces "declared now, checked later" (Dec 18) for the release and for completeness. On the certificate these facts move from assumed to checked at run time. Case I4 is reworded.
  - *For the prototype only:* the sets are internal to the library (reached through `kind` and `release`), both failures of P20 are errors, and the elements are read from the checksum-verified GTF in the study's data folder. Jane's longer-term design (meanings built from public set objects; an unspecified domain when a table is not complete) is logged in `docs/decisions.md`.
  - *I3* keeps only its first branch (an undeclared operation on an ID column raises when called). *P4* is deferred: neither merge exists, and in the current design Lean proves statements about a run and does not compute on records.
- **2026-12-20 (Jane, approved the change; wording by Claude):** loaders are methods of the run. A notebook writes `run = ef.start(...)`, then `run.load_gtf(...)` and `run.load_parquet(...)`, in place of `ef.load_gtf` and `ef.load_parquet`. Each loaded table remembers its run, so later steps on it are recorded there. Reason: the library then keeps no hidden module-level state. Jane: "I am okay changing the notebook api." Earlier amendments that name `ef.load_gtf` and `ef.load_parquet` are read with this change. No property changed; the golden notebooks were edited to match, and the golden records, Lean files and certificates are unchanged.
- **2026-12-26 (Jane asked for the change; wording by Claude; awaiting Jane's approval of this wording):** one goal for the demo. Jane: "it would be a more coherent story if all of the examples were trying to do the same thing, one correctly, three incorrectly." The goal of cases A1 to A4 is **log1p of gene-level TPM**. Where the done-condition and the case table above say "certified as gene-level TPM" or "not certified as gene-level TPM", read "log1p of gene-level TPM". The cases become: **A1** as before, then `log1p` of the summed values as the last step: certified. **A2** as A1 with the mean: contingent, with the same condition as before (the logarithm changes nothing about when the mean is right). **A3** as A1 with GTF 19: fails at the join. **A4** as A1 with `log1p` taken before the sum and not after: contingent; the output agrees with the goal exactly where at most one transcript of the gene has a nonzero TPM. A4 is no longer a nice-to-have. The estimate flag (case A7) is unchanged and still a nice-to-have.
- **2026-12-30 (Jane asked for the change; wording by Claude; awaiting Jane's approval of this wording):** one folder per run. Where the text above lists `staging/` and `lean/` in the study directory, read: everything a run produces is in `runs/<run>/` (the "staging record" is `runs/<run>/record.jsonld`). Jane: "anything which is written by a human or LLM has a home that lives outside of the run directories. When an epiform command uses such a file, it persists a copy of it to the run directory." No requirement changes.
