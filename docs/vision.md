# Epiform: Vision (working draft)

*Snapshot of the vision as of December 11, 2026 (architecture decisions from the "Map Maceratus prototype architecture" thread, Dec 4–11, are in §5.9), first synthesized from the "Synthesize a unified Maceratus vision" thread and three source documents: SciCore (primary), Sheaf (first iteration), and Warrant (idea buffet), plus the parts of Jane's companion doc on algebraic provenance and Toulmin argumentation that held up under review. This describes what Epiform should become. It is not the proof-of-concept scope, which will be cut down separately.*

**Changes since the December 2 snapshot:** Toulmin roles for the arguments leg (§3, §5.1); "unsupported" vs. "falsified" (§5.6); risk profiles and salvageability as homomorphisms, and why probability isn't one (§5.6); study-specific obligations from domain experts (§5.4); interim plan for checking the LLM's Lean model of a script (§5.5); leakage as plain reachability, with the provenance-token idea dropped (§6.2); multiple testing via the graded monad, now decided (§6.3); temporal leakage (§6.4); updated ledger, open questions, and unverified items.

**Changes on the evening of December 3 (after the prototype-readiness review):** the Epiform Python library as the main capture route (§5.4a, §5.5); why Lean, and which rules are worth proving (§5.2); how warnings exist in Lean (§5.4); who writes which part of a study's Lean (§5.5); the graph as a recipe, the catch-all rule, and false passes vs. false alarms (§6.2); two candidate demos where Lean changes the verdict (§6.5); tool cards (§5.3a) and "meet users where they are" (§4) from earlier the same day. The review itself is in `prototype-readiness-review.md`.

**Changes December 4–7 (prototype architecture thread):** "cards" retired as a term (§5.3, §5.3a); the knowledge graph is RDF (Oxigraph for the prototype); sources of truth split by kind of fact (§5.1); study-to-study imports and graduation deferred (§5.8); Polars-plan capture dropped (§5.5); the target stack, run records, wrapper design, the Lean generator and expression templates (new §5.9); prototype scope decisions (§5.9); new open questions (§8) and unverified items (§9).

**Changes December 7–10:** KG layout (core releases, study, run and per-machine graphs), result state "needs re-verification", verification levels, how the core KB is authored (changesets), roles and entity-typed ID systems, the threat model, plain-Polars demo findings, project structure and main classes, study directory, toolchain and demo data (all in §5.9); repository shape updated (§5.7).

**Changes December 10–11 (while writing the toy-prototype spec, `docs/specs/2026-12-10-toy-prototype.md`):** two Lean files per study and no LLM formalization of code (§5.5); the run record is JSON-LD and is part of the study's KB (§5.4a); operations on ID columns and declared ID mappings, certificate labels, slicing plus whole-run summary facts (§5.9); a consistency pass on Dec 11 removed text that still described LLM-written study Lean (§5.4a, §5.5, §7, §8).

**Status labels used below**

- **Decided**: Jane has settled this.
- **Leaning**: Jane's current direction, not final.
- **Open**: an unresolved question.
- **Suggested**: Claude proposed it during the discussion, and Jane hasn't explicitly adopted it yet.
- **Carried over**: from the SciCore blueprint, not yet revisited in discussion.

---

## 1. Thesis

Scientific datasets and analyses don't carry their own meaning or their own assumptions. Which genome build, which annotation release, which split, which statistical preconditions: that knowledge lives in people's heads and gets lost between hands. As AI agents generate and run more scientific workflows, silent methodological errors multiply, and social trust (prestige, manual review) can't keep up.

Epiform is a growing, shared body of formalized knowledge about science, statistical methods, datasets and computational tools. Each new piece makes the next analysis easier to check. The goal is **not to make it impossible to be wrong**. The goal is to make users (human or AI) aware of where the weak points are, suggest how to fortify them, and persist that information so later reusers inherit it. *Progress, not perfection.*

**The name.** *Epiform* joins *epistemology* and *formalization*. "Epi" also means "over": a formal layer sitting over the analysis. The project was called *Maceratus* until December 14, 2026 (Latin for "softened by soaking", after Grothendieck's rising-sea image: instead of cracking a hard walnut with a hammer, you immerse it until it softens). The image still describes the approach: formalized knowledge accumulates until hard research problems give way.

## 2. Alignment with Astera's Open Science aims

Astera's Open Science interest is open research whose outputs are machine-readable, easy to reuse, and suited to LLM-assisted research. Epiform addresses this directly:

- **Machine-readable outputs.** Every study yields an Assumption & Provenance Certificate (§5.4) plus knowledge-graph entries that agents and people can query.
- **Reuse with inherited caveats.** Warnings, assumptions and lineage travel with results, so a reuser knows what a result rests on (§5.6).
- **LLM-assisted research.** Hard checks and precise error messages give agents a deterministic signal to repair against (§5.5). Prose annotations in the KG give LLMs the context that formal statements lack.
- **Trust without gatekeeping.** Auditable, explicit assumptions take the place of "trust the journal."

*Carried over:* SciCore also pointed to a Life Sciences track angle (a verifier and reward signal for bio-AI agents), and an OncoVerify vertical wedge in genomic oncology built on Jane's 7 years of domain experience.

## 3. What Epiform checks

**Decided:** Epiform is the whole multi-part system. It checks three kinds of objects:

1. **Pipelines.** Is the computation methodologically sound? (No leakage, valid statistical preconditions, multiple-testing handled.) *Lineage: SciCore.*
2. **Data meaning.** Are the data what they claim to be, and are they combined compatibly? (Reference builds, ID system versions, units, lineage.) *Lineage: Sheaf.*
3. **Arguments from evidence.** Does a chain of reasoning from cited results actually follow? (Explicit context transfers, approved inference steps.) *Lineage: Warrant.* **Leaning (from Jane's companion doc):** structure arguments with Toulmin's roles (claim, grounds, warrant, backing, qualifier, rebuttal) as the schema for argument nodes in the KG and for the certificate. A warrant is the inference rule that licenses moving from grounds to claim, backing is what supports the warrant (often an audited axiom or prior study), the qualifier carries persisted warnings and confidence, and rebuttals are recorded challenges, including falsifications. How checking works on this schema hasn't been worked through.

## 4. Guiding principles

- **Rising sea, not bespoke checks (Decided).** Prefer general, reusable abstractions over checks built for one bug. For example, the hg19/hg38 tx2gene bug should fall out of a general typing rule for joins, not a special rule about tx2gene maps. Components are "lego bricks" that combine into many different checks.
- **Many small rules, chained (Decided).** Complex workflows are validated by composing simple axioms and hypotheses (per-operation rules), not by one monolithic analysis.
- **Black-and-white stops; shades of gray warn (Decided).** Unambiguous errors (mixing ID versions, any patient-level leakage) are hard stops. Gray issues (a t-test on roughly normal data) let the user proceed with a warning that is **persisted into the research output**.
- **Strict by default, configurable (Decided).** The line between black-and-white and gray is itself sometimes gray. Defaults are conservative, and users may soften them. Examples of hard stops under defaults: a build mismatch even when the build was inferred with 95% confidence, and any patient-level leakage.
- **Automate first, LLM second, always labeled (Decided).** Generate proofs from hard-coded rules wherever possible. Let LLMs attempt the rest. Always record which proofs were rule-generated and which were LLM-generated.
- **Transparency about every assumption (Decided).** Not all axioms are equal. Every assumption a result rests on should be traceable to its source, confidence and audit status.
- **Meet users where they are (Decided).** Using Epiform must not mean forcing every step of an analysis into a Python script. Real pipelines chain command-line tools with shell scripts (samtools, bowtie, Salmon), analyze in R, and manipulate tables in Polars, pandas or plain SQL. The Lean side is built from **implementation-agnostic building blocks**: a join, filter or projection is reasoned about the same way wherever it runs. Supporting each language and environment will take time and an active community. The prototype starts with Polars in Python (§5.5), and that is a starting point, not a boundary. What Epiform does ask is that users write a small amount of Python to say how the pieces fit together and to wrap each step, whether that step calls a Python function or runs Salmon (§5.4a). That is a much smaller ask than writing everything in Python, or learning Lean.
- **Category theory as a guiding light (Decided).** Use a categorical construct when it genuinely clarifies part of the design (as UMAP does), but never block progress by forcing Epiform into a custom CT framework.
- **The same goes for provenance algebra (Decided).** Provenance semirings earn their place where they compute something (risk-profile filtering, salvageability, §5.6). Epiform is not forced into a provenance-semimodule shape where plain structure does the job: leakage turned out to be plain reachability (§6.2).
- **Parked ideas stay parked (Decided).** The operator-algebra connections in Jane's companion doc (Fell bundles, theorem translation) wait until a working prototype exists, and are not part of any Astera pitch.

## 5. Architecture

### 5.1 Knowledge graph: the source of truth (Decided)

A knowledge graph (KG) sits above everything and tracks how the pieces relate. It carries information that Lean can't express.

**Which component owns which truth (Decided, Dec 4).** Several sources of truth are acceptable as long as each kind of fact has one owner. **Lean owns the content of axioms** (Lean checks what the Lean file says). **The KG owns facts *about* axioms** (origin, confidence, audit status, falsification flags) **and the facts Lean takes as input** (which release a file is, the types of its columns). Axiom hashes keep the two aligned. **On a hash mismatch (Decided):** until it is resolved, anything depending on that axiom fails by default and passes only with a manual override; resolution is manual (a human or an LLM) at first, with a programmatic approach to explore later.

The KG contains:

- **Axiom nodes.** Each records its origin (e.g. an empirical observation), confidence, edges back to the dataset, paper or analysis that produced it, audit status (audited? by whom?), and a pointer into Lean. *Suggested:* point via a stable axiom ID rather than a module and name path, so pointers survive reorganization. A **checksum** of the axiom's statement detects when the Lean content changes (Decided, as a first mechanism).
- **Dataset nodes.** Local copy location, a link to the KB's information about the dataset release (§5.3), and lineage edges.
- **Study and output nodes.** Which outputs depend on which assumptions and earlier results, at the granularity of individual outputs.
- **Argument nodes (Leaning).** Toulmin-role edges (grounds, warrant, backing, qualifier, rebuttal) connecting claims to the outputs and axioms they rest on (§3).
- **Prose annotations** on entities and relationships, written for both humans and LLMs.

### 5.2 Lean library: the formal backbone

Lean 4 is the checking engine. Expected content, much of it **definitions and typing rules written once**, not axioms:

- **Core data abstractions (Decided direction).** Dataframes, schemas, and typed operations (join, groupby, filter, projection, arithmetic). Example rule: X can be joined with Y on `X.a == Y.b` only if `X.a` and `Y.b` have the same type. These operations are **implementation-agnostic** (§4): Polars, pandas, R and SQL code all map onto the same core operations. **Open:** the "same" operation differs between implementations in ways that matter for checking (e.g. how null keys match in a join, how duplicate keys multiply rows, pandas' implicit index alignment in arithmetic). Each implementation therefore needs its own mapping onto the core operations, stating where it deviates.
- **One type per version of each identifier system (Decided).** E.g. GENCODE 38 transcript IDs and GENCODE 19 transcript IDs are distinct types. **Unversioned IDs are not allowed** (Decided; refined Dec 10: this applies to ID systems whose format carries a version, such as GENCODE/Ensembl `.N`. For systems with no in-ID version, the release is established by identifying the file). If a file's version can't be determined, the pipeline isn't trusted for serious work, and the user is told to re-download from a known source.
- **Tool contracts.** Small, auditable statements of what an external tool guarantees (e.g. Salmon's output transcripts come from its index), written once and reused. *Carried over:* SciCore's pattern of wrapping external functions as `opaque` declarations with `axiom` contracts, so Polars or C code is never reimplemented in Lean.
- **Domain rules.** E.g. compatibility between reference releases.
- **Per-operation dependency rules** for leakage (§6.2) and a **test-budget index** for multiple testing (§6.3).
- *Carried over:* statistical preconditions as typeclasses, dischargeable either structurally (proved from upstream steps) or empirically (a runtime diagnostic, recorded as such). Under the "gray zone" principle, an empirical discharge produces a warning with its epistemic status, not a proof of the property.
- *Carried over:* compiling ontologies (OBO Foundry, via LinkML/OWL 2 EL) into Lean types and instances.

**Why Lean, and not a checker script (Decided).** A short Python script can find the simple leakage cases from a record of operations (`sketches/leak_check_sketch.py` does it in 83 lines), so the simple cases alone don't justify Lean. Jane's reasons for Lean:

1. **The principle is stated, not buried.** R, its transitivity, and the leak condition are written down explicitly. Adding a rule means stating how an operation's outputs relate to its inputs, not editing a checker's control flow. *(Claude's note: this argues for a declarative rule language in general; Datalog would also qualify.)*
2. **Clean division of labor.** The wrappers record what happened; Lean proves things about it. Splitting proofs between Python and Lean would be bad design, and other use cases need Lean's strengths anyway.
3. **Rules can be proved, not just assumed.** Lean connects to Mathlib. Over time an axiom about an operation can be replaced by a proof from the operation's definition, which reduces reliance on unproven axioms and the risk of assuming something false. This is the reason specific to Lean: a script can apply a rule but can't show the rule is true.

**What remains an axiom (Decided).** A proof about the mean is a proof about a mean defined in Lean. The link to the tool that actually ran is still an axiom of the form "this function does what it says on the tin" (Polars' mean computes the mean), because nobody is verifying the Rust. Jane prefers this kind: one such axiom per operation is easier to trust than many axioms about which rows depend on which, and it is reused in far more places. The tin has to be written down precisely (e.g. tools differ on the default divisor for standard deviation).

**Which rules to prove first (Decided).** The narrowing rules, because those are the ones where a mistake gives a false pass (§6.2).

**Who writes axioms: Open.** Jane expects the answer to be "it depends." The use-case walkthrough so far suggests three kinds of material: general rules and definitions (written by hand once, in core), tool contracts (written once per tool), and facts about specific datasets (generated from the KG, §5.4). This hasn't been settled.

### 5.3 Information about data, and lineage: "Context7 for open data" (Decided)

**Terminology (Decided, Dec 5).** Earlier drafts said "data cards" and "tool cards". Those terms are retired: the knowledge base holds *information about data and tools* that interacts with other entities, so the subgraph that would count as one dataset's or tool's "card" isn't cleanly bounded. Structurally, the information about a dataset is a subgraph (release, files with checksums, column nodes with Lean types, pitfalls), not one node. Long prose lives outside the KG (§5.9).

Lineage is essential: the hg38 Salmon reference and the hg19 tx2gene map in the motivating bug were each downloaded from *somewhere*, and that information was lost.

- **Information about datasets** covers source, version, quirks and pitfalls in prose for LLMs and humans, formal assertions, and **checksums**. Served to agents in the style of Context7 (an MCP-style server). *Lineage: Sheaf.*
- **Download-time tagging (preferred).** When Epiform performs the download, it links the local copy to the dataset release automatically.
- **Porting existing pipelines.** For files already on disk, Epiform asks the user where a file came from and tries to match it to a known release. It first narrows candidates using whatever is known (e.g. "an Ensembl tx-to-gene map, version unknown"), then compares checksums.
- **Tiered identification (Decided).** Each tier is recorded on the KG edge:
  1. Exact checksum of the bytes.
  2. Canonical checksum (decompressed, sorted, normalized, then hashed).
  3. Content fingerprint: overlap between the file's identifier set and each known release's. Reports a *range* of consistent releases rather than guessing one. *Lineage: Sheaf.*
  4. User confirmation.

  Files identified only at tiers 3–4 count as "build uncertain," which triggers hard stops for build-sensitive operations under strict defaults.
- **Derivation edges (Decided).** When Epiform itself transforms a file (sort, subset, re-save), it records `new file = f(source file)` with the new checksum, so lineage is kept rather than reconstructed.

### 5.3a Information about tools (Decided direction)

Some tools do a specific job that doesn't factor through primitive table operations: samtools, Salmon, UMAP, an algorithm that detects planets from occlusion. The KB holds information about each one, the counterpart of the information about datasets:

- How to install and use the tool.
- What it assumes about its input data.
- What it guarantees about its output, pointing to Lean types (e.g. a `TPM` or `FPKM` type for Salmon's quantification output).
- Prose for humans and LLMs, as for datasets.

This information is the human- and LLM-readable side of the tool contracts in the Lean library (§5.2). It lives in the KG, and the contract is the formal statement it points to. *Related prior work: bio.tools and EDAM (Sheaf ledger row, §7).* **Per version (Decided).** The information states explicitly which tool version it covers, because it will lag behind tool releases. If a user runs a version Epiform has no information about yet, it warns them and recommends downgrading to a covered version where possible.

### 5.4 Studies and certificates

- **Study-scoped assumptions (Suggested; Jane said this "makes sense").** The shared library states general theorems with hypotheses, e.g. "if both inputs are release R, aggregation is valid," and says nothing about specific files. Each study has its own Lean file, generated from the KG, that declares study-local axioms for facts about its own files (e.g. "this quant table is GENCODE 38"), each tied to a stable ID. Empirical facts about files always enter as assumptions somewhere, because Lean can't observe a file. Scoping them to the study keeps the shared library clean.
- **Assumption & Provenance Certificate (Carried over).** Generated from `#print axioms` on the study's results plus KG annotations. It separates verified guarantees from explicit empirical, ontology and study-local assumptions, and it carries all persisted warnings.
- **How warnings exist in Lean (Suggested; stated here because the prototype depends on it).** Lean accepts or rejects; it has no "pass with a warning." A gray-zone issue therefore enters as a *labeled assumption* (e.g. "normality checked empirically, not proved"), and the certificate reports it. Strictness settings (§4) are then a choice of which kinds of assumption the axiom gate allows.
- **Study-specific obligations (Decided direction).** At the start of a study, rules that depend on the situation can be fixed up front, such as the time horizon and the definition of a short-censored case for a prediction study. Domain experts usually give this guidance at the start of a project anyway. In Epiform, a domain expert can hand the team these rules encoded in Lean. They are **obligations**: goals the final analysis must prove it satisfies. They are not axioms the analysis may assume. The certificate lists which obligations were discharged and how.
- **Axiom whitelist gate (Carried over).** CI rejects `sorry`, `native_decide`, and unauthorized axioms, so an LLM can't make an error go away by inventing an axiom.

### 5.4a The Epiform Python library (Decided direction)

Query plans can't show most of what the checks need (§9), and nothing in a plan says what role an object plays. The missing piece is a Python library that the user's script calls.

- **Wrappers.** The user wraps the objects and steps of the pipeline: dataframes, models (scikit-learn, PyTorch, XGBoost, through optional dependencies so the package stays light), command-line steps such as Salmon, and performance metrics.
- **Roles are declared.** Wrapping is where the user says what something is for. A metric is declared with its intended use, e.g. "validates the model on unseen data."
- **A structured record.** The library writes a JSON-LD file (one named graph per run, PROV-O vocabulary; decided Dec 7, see §5.9) recording everything that happened to the wrapped objects during the run. If a wrapped model is trained on a wrapped dataframe, both record it. A validation metric can be traced to the data fed to the model to compute it and to the data the model was trained on, so the record itself says that a proper verification must include a leakage check between those two datasets.
- **What the record is for.** (1) Generating the study's Lean code (§5.5). (2) Being part of the study's local KB: once a run is accepted, its named graph becomes part of the study's knowledge (the study graph records "accepted run + hash"; nothing is copied). (3) Potentially being integrated into the core KB when study results are onboarded to core, which requires the strictest verification level (rerun everything; §5.9).
- **Rules that limit what escapes.**
  - A wrapped performance metric must trace back to a wrapped model, wrapped training data and wrapped validation data.
  - A metric that was never wrapped can never be a Epiform research output.
  - Epiform is open about not seeing anything that happens before wrapping. Users are encouraged to wrap as early as possible, ideally by importing data through the library using the KB's information about the dataset, so it arrives already wrapped with what Epiform needs.
- **Checksums at import.** Importing through the library computes checksums and persists them as study outputs, so if a rerun differs because the data drifted, the cause is identified at once.
- **Broad strokes first.** Wrappers target interfaces before specific classes: what can be recorded for *anything* exposing `fit` and `transform`? Bespoke wrappers for an algorithm's quirks come later, as needed.
- **Each wrapper is itself a claim** about how a tool uses its inputs, so wrappers are tool contracts with the same per-version upkeep as the information about tools (§5.3a).

**Known limits (Open, not blocking).** Anything that leaves a wrapper (a conversion to NumPy, a call to an unwrapped function) is invisible, so a clean record means "no problem among what was watched." Declared roles are trusted, so they are assumptions and belong on the certificate. The record covers one run (§5.5, known gap).

### 5.5 Automation and the LLM loop

- **Proof generation (Decided):** rules first, LLM for the remainder, labeled by origin.
- **Capture (Decided direction).** The Python library's record (§5.4a) is the primary route from a script to its Lean model. *(Dec 4: the Polars-plan route is dropped as vestigial; text below that mentions plans is kept for history.)* Polars plans were once one source the library could draw on, not the route itself: lazy plans show joins, filters and aggregations, but eager operations, splits, model fits and statistical tests never appear in them (§9).
- **Who writes which part of a study's Lean (Decided direction; updated Dec 11).** Facts about files come from the KG (§5.4). The model of the pipeline comes from the library's record. Both are written by the generator, never by an LLM. Proofs come from tactics and rule-based automation first; an LLM writes only the proofs those can't finish, and they are labeled (see "Two Lean files per study" below).
- *Carried over:* domain-specific error messages (e.g. `CoordinateMismatch`, `DataLeakage`) fed back to an LLM for closed-loop repair.
- **Two Lean files per study (Decided Dec 10; replaces "the LLM writes study Lean directly").** (1) A **generated** file, written by Python from the study's KB (study graph, accepted run graphs, pinned core release): facts about files, the pipeline as a definition, and the goal statements for study rules and other requirements. It is byte-identical for the same KG snapshot. (2) A **proof** file that imports the generated file and proves (validates) those goals. It may not change the goal statements or add axioms; CI checks both. Proofs use **tactics and rule-based automation first**, to prove as much as possible without LLMs; an LLM writes only what remains, and each proof is labeled by origin (rule-generated or "LLM-written", with an audit status). Polars plans are no longer used (§5.5 capture). *History:* Warrant's idea (LLM emits only structured JSON, never Lean) was not adopted as too restrictive; an interim plan (Dec 3) had the LLM write study Lean directly with Polars plans as tools, which the generated file now replaces.
- **Python to Lean (Superseded Dec 4–6 by §5.9).** *Original text:* Until the rising sea supports an AST crawler, an LLM formalizes the Python script in Lean, using Polars plans as tools. Polars in Python is the **prototype's** starting point only (§4). Other environments (shell pipelines, R, pandas, SQL) are vision-level and need their own capture routes, which are **Open**.
- **Faithfulness of the generated model (Decided as interim mitigations; reframed Dec 11).** The axiom gate stops a proof from inventing axioms, but it can't tell whether the generated Lean describes the script correctly. That now rests on the wrappers and the generator, not on an LLM's reading. The mitigations:
  1. **Trace, don't read.** A thin Epiform wrapper around Polars records each operation as it executes, like an autograd tape. The Lean model of those parts is built from the trace, not from the LLM's reading.
  2. **Guards as explicit assumptions.** Where the trace passed a branch, it records the condition that held (borrowed from TorchDynamo's guards). Each becomes a labeled assumption on the certificate: "valid for runs where this held."
  3. **No LLM formalization of code (Decided direction, Dec 11; replaces "the LLM fills only gaps").** The chain is code → KB → Lean, all generated: wrappers write the run record into the KB, and the generator writes the study's Lean from the KB. LLMs only ever see Lean, and only write proofs that tactics and rule-based automation can't finish (labeled "LLM-written" with an audit status). Code the wrappers can't capture is not formalized by an LLM: an uncovered call goes to the catch-all (every result depends on everything passed in), and a value that escapes the wrappers is never certifiable. **Data-dependent branches: no strategy yet (Open).** Item 2's guards are one candidate, but it is not decided how a Python `if` on a wrapped value is recorded (the wrappers' dunders may raise); see the known gap below.
- **Known gap (Open, not blocking the prototype):** a record of one run misses implicit flows, where data chooses which path runs. With `if validation_score < 0.8: drop a feature and retrain`, the record shows a clean chain from training data to final model, yet the validation set decided which model was kept. How much Epiform must see beyond the record is unresolved (§6.2).

### 5.6 Trust: auditing, risk profiles, falsification

- **Audit status on axioms (Decided).** The KG records whether each axiom has been audited and by whom. A priority during an Astera residency: a user-friendly auditing interface, and recruiting domain experts to audit the target depth slice.
- **User risk profiles (Decided).** Users filter which assumptions they accept, e.g. "only axioms audited by human domain experts."
- **Falsification and quarantine (Decided).**
  - When an axiom is falsified, every output that depends on it, directly or transitively, is flagged and **blocked from reuse in new studies** until it is salvaged or reworked.
  - Nothing is deleted automatically. A person determines whether a result truly depends on the falsified axiom and whether it can be salvaged.
  - Because Epiform tracks dependencies at the level of individual outputs rather than whole papers, transitive spread doesn't throw out the baby with the bathwater.
  - A falsification carries its own justification, represented in Epiform like any other research output.
- **Who may falsify (Open).** Too early to decide. Wikipedia-style dispute handling is a possible inspiration.
- **Unsupported is not falsified (Decided).** A result is *unsupported* when every line of support it rested on has been lost (e.g. all its backing axioms were withdrawn). It is *falsified* only when positive evidence shows it is wrong. The two are distinct states in the KG, with different consequences for reuse and different justifications.
- **Risk profiles and salvageability as homomorphisms (Suggested, from the companion doc; kept after review).** If each output records which assumptions it used, as a provenance polynomial in ℕ[X] (Green–Karvounarakis–Tannen 2007), then:
  - a risk profile is a map sending each assumption to "accepted" or "not accepted", and whether an output survives the profile is computed by a homomorphism into the Booleans;
  - "can this output be salvaged if x is bad?" is the same computation with x set to 0, which is deletion propagation.

  Caveat: this works cleanly for row-style operations and monoid aggregates (sums, counts). t-statistics, regressions and Benjamini–Hochberg are nonlinear, so for them the polynomial records *which* assumptions were used, not *how*.
- **Probabilistic confidence (Open).** Probability is **not** a homomorphism from ℕ[X], because sources shared across lines of support would be counted twice. Logits don't fix this. Two workable routes:
  - **Cheap bounds:** the best single line of support gives a lower bound; summing over lines, capped at 1, gives an upper bound.
  - **Exact values via knowledge compilation:** rewrite the Boolean lineage as a circuit (OBDD or d-DNNF) whose ORs are mutually exclusive and whose ANDs share no sources, then evaluate it bottom-up. Sensitivities to each source come out cheaply. The worst case is exponential (the general problem is #P-hard). ProbLog and Scallop work this way.

  Whether Epiform needs numeric confidence at all, or only audit status and warnings, is undecided.

### 5.7 Repository shape (Decided)

Start **monolithic for both** the Lean library and the KG while contributors are few. This follows the Mathlib precedent: proofs depend on exact definitions, so separate Lean libraries suffer badly when their dependencies change versions. Keep the option to split later:

- Per-domain directories inside the monolith, with an import rule enforced in CI (core never imports a domain module; domain modules use each other only through core).
- Stable axiom IDs rather than path-based pointers.
- Explicit core versioning from day one.

Long-term shape: **Leaning** hub-and-spoke (a solid core with domain modules around it).

**Update (Dec 10).** The prototype is one monorepo holding the Lean core, the Python library and the KB changesets and releases (§5.9). The KB itself lives in a store, with releases as canonical snapshots, not as hand-edited files.

### 5.8 Reusing study results (Open; deferred)

**Deferred (Decided, Dec 4).** Study-to-study imports and graduation into core are later nice-to-haves, out of prototype scope. Jane's long-term view is undecided; the worry is mainly a sprawl of *builds* (Lean dependencies) rather than of claims (KG edges). A hybrid was discussed: Lean imports only from core, while the KG links studies by citation-by-statement; its catch is that a study can only restate another's result if it has the types the statement uses, so types tend to move toward core.

Results need a path into later work. Options on the table:

- **Graduation:** promote a study result into the library (Jane's proposal).
- **Direct imports** of studies by other studies. This risks the version-skew problems that led Mathlib to a monorepo.
- **Citation by statement (Suggested):** a later study declares an earlier result as a study-local assumption, pinned by the statement's checksum and linked through the KG to the earlier certificate. Flags then propagate along KG edges.

Open sub-question: when a result graduates, do its file-specific assumptions travel with it, or is it generalized to "any dataset satisfying these properties"?

### 5.9 Target stack and prototype decisions (Dec 4–11)

*From the "Map Maceratus prototype architecture" thread. Status per item.*

**Knowledge graph**
- **RDF, with Oxigraph (pyoxigraph) for the prototype (Decided).** Reasons: named graphs give a built-in separation of core and study data (Neo4j Community is limited to one user database and has no named graphs); open standards and FAIR fit for Astera's "research outputs for machine use"; OBO ontologies; embedded, pip-installable; text formats that diff in git. Accepted costs: SPARQL property paths can't return paths (pull a subgraph with `CONSTRUCT` and walk it in Python), more verbose reified edges, a smaller open-source store ecosystem, SHACL run outside the store.
- **Edges with properties** (lineage, identification tier, audits) are modeled as nodes, the standard RDF pattern. Property graphs would need the same for anything that must be *pointed at* (audits, falsifications, warrants).
- **Open-world reasoning for meaning, SHACL for checks.** OWL's monotonicity makes merging modules safe; closed-world checks ("this column has no versioned ID type") are SHACL's job.
- **Contents (Decided):** information about data and tools (as subgraphs), facts about axioms, dataset lineage (reified edges), study outputs and the computational graph that produced them (full graph kept locally; a graduated result would point back to it). Also needed (agreed): the ID-system vocabulary, certificates, overrides, study obligations, role declarations, run environment (versions, KG snapshot), agents (people/LLMs), status changes over time. **Vocabularies:** PROV-O for lineage and computation, DCAT for dataset descriptions (Suggested; Jane agreed to use PROV-O now).
- **Prose lives outside the KG (Decided).** Long-term direction: a vector store (e.g. Qdrant) for semantic search over prose about data, tools and other entities, derived from the prose files. Not in the prototype.
- **Toy needs (agreed):** dataset information with column nodes, the ID-system vocabulary, local copies with identification edges, one study's operation-level graph with roles, axiom facts (ID + hash), a certificate.
- **Named-graph layout (Decided, Dec 7).**
  - `core/vN`: one **immutable graph per core release**. A core release is a *pair*: a Lean core commit plus this KB snapshot, moving together. It holds the ID-system vocabulary, information about public datasets and tools, and facts about core axioms.
  - `study/S`: one per study. It holds the study's rules and obligations (loaded from `study.toml`, with the file's hash), information about study-specific datasets, the pinned core release, the list of accepted runs with their hashes, certificates and result states.
  - `run/R`: one per run. It starts as a staging JSON-LD file and **keeps its own graph name** once accepted. Integration is validation plus an "accepted run + hash" triple in the study graph; nothing is copied. It holds the computation graph, role declarations and run environment.
  - `local/<machine>`: local file paths, never shared. Study graphs hold only release + checksum.
  - **No separate summary layer** (Decided): RDF nodes are cheap and the focus is public data.
- **Core changes and re-verification (Decided).** When core moves to a new release, studies are re-checked automatically. A study that fails is put in a third state, **"needs re-verification"**, distinct from *unsupported* and *falsified*. (Post-prototype concern: without study-to-study imports, reuse waits for core releases.)
- **Verification levels (agreed vocabulary).** (1) read the certificate; (2) re-check the proofs from the generated Lean file and the core release, with no data and no computation graph needed; (3) regenerate the Lean from the run graphs and the KG snapshot; (4) rerun everything from code and data. Onboarding study results into core: level 4. Importing from core into a study: lighter. A future study-to-study import: level 3 by default.
- **How the core KB is authored (Decided, Dec 10).** Through Python editing utilities that emit **changesets**: the quads added and removed, plus author and justification, rendered as a readable summary for review. Merging applies a changeset to the working core graph. A release is a canonical, sorted N-Quads snapshot. Each changeset is a PROV-O activity, so the core's own history is provenance. For the prototype, a seed script builds `core/v1`.
- **Sensitive data (Tabled).** The initial focus is open data, which fits Astera's Open Science track. Noted for later: literals and ID sets (e.g. a split filter's patient-ID list) can carry data into run graphs; checking that results don't depend on sensitive fields is a possible future use case.

**Run records and the library–KG connection**
- **Staging, then integration (Decided).** Data work is iterative (notebooks), so each run writes a **staging record** by default; a separate step integrates it into the study KG once the work solidifies.
- **Format: JSON-LD (Decided).** Each run's record is its own named graph (`@id` + `@graph`; Oxigraph's JSON-LD parser emits quads under that name). Tools read it; an interactive UI is a post-prototype goal.
- **No REST/orchestration layer in the prototype (Decided).** The library talks to the store directly. Jane expects a central orchestrating API long term.
- **Lineage fields** should match what DataLad records (URL, checksum, command, inputs, outputs), so DataLad can later produce records without changing their shape (Suggested).

**Wrapper library (Leaning, from Jane's monad hunch; notes in `hunch-notes-wrapper-monad.md`)**
- **Written mostly from scratch (Decided).** Prior art reviewed Dec 5: nothing worth forking. pandera (maybe), DataLad (revisit later), OpenLineage (ideas only, e.g. its DIRECT/INDIRECT column-lineage taxonomy).
- **The record is a dependency graph,** one shared graph per run, with **node identity** doing the work: a node is an ID, an edge a pair of IDs, merging is set union. The refactoring invariances (regrouping code into cells or helpers, or wrapping with no operation, doesn't change the record) are the monad laws; **the plan is to prove them in Lean over `Finset` (Decided as a goal; not yet established, and nothing has been proved)**, with differential tests comparing the Python and Lean merges.
- **OO facade over a functional core.** Typed core functions (`filter(df, ...)`) keep mypy happy; users write `df.filter(...)`. Explicit facade methods cover the key operations (Polars `filter`, `select`, `group_by`, `join`, ...; scikit-learn `fit`/`predict`, `fit`/`transform`). Anything else goes through a `__getattr__` fallback that **wraps its result**, logs the call as *uncovered*, and lets the catch-all rule apply. Dunders (`df["col"]`) may raise in early versions as long as an alternative path exists.
- **Mutation.** A new node ID on every mutation (like compiler SSA). An uncovered fallback call also gives `self` a new ID (Suggested). `__setattr__` guards attribute assignment; `__array__`/`__array_interface__` raise, so wrapped objects passed to unwrapped scikit-learn code fail loudly (Jane). For in-place edits like `model.coef_[0] = 5` (Suggested, pending): read-only NumPy views on attribute access, plus state fingerprints (hash after each tracked operation, recheck later; mismatch means untracked mutation).
- **Users are told plainly** that only wrapped objects and operations are tracked.

**Polars expressions and Lean**
- **Polars' own expressions** are captured (no Epiform `ef.col` builder unless needed) (Decided for the prototype).
- **Grouping by shape (Decided direction).** Inside a wrapped `select`/`with_columns`/`agg`, at call time, expressions are templatized (column-name leaves → variables; literals are *not* abstracted, for now) and grouped by template, essentially anti-unification. The record holds each template once plus its column set. A one-variable template becomes a Lean function `ColName → Expr`.
- **One dependency rule per expression node type**, composed along the tree, written once in core. Proofs quantify over the column sets (`∀ c ∈ F`), so the number of cases is the number of templates, not the number of columns. *Example (Dec 6):* a table has 20,000 gene-expression feature columns plus a few metadata columns (IDs, visit, label). The pipeline normalizes every feature column with one expression shape, `(pl.col(c) - pl.col(c).mean()) / pl.col(c).std()`, and passes the metadata columns through unchanged. Grouping gives two templates, one over the feature set F and one over the metadata set M, so Lean proves one statement `∀ c ∈ F` and one `∀ c ∈ M`: two cases, not 20,000. Concrete facts about the sets (disjointness, membership) are checked by the generator and entered as labeled study facts.
- **What the run record must say** for a leakage verdict: which columns feed the model, and whether a step happens before or after the split.
- Framing: **precise, compositional reasoning inside declarative languages** (Polars expressions now, SQL later), **conservative containment at the Python boundary** (fail loudly, catch-all, fingerprints).

**How Lean gets facts from the KG**
- **A Python generator** queries the KG and writes the study's **generated** Lean file (`Study_<id>.lean`): imports of core; study facts as study-local axioms tagged with KG IDs; **the pipeline as a definition** built from the run record; goal statements from core templates plus obligations. A separate **proof** file imports it and proves the goals (§5.5: tactics first, then an LLM, labeled; it may not change goal statements or add axioms). The build result and `#print axioms` become the certificate, written back to the study graph.
- **The user chooses** whether to only generate or to generate and validate (Decided).
- Alternative considered: a Lean macro reading an exported snapshot during elaboration (less inspectable).
- In the ID-mismatch demo, the catch is a **type error** in the generated join; no proof is attempted.

**Prototype scope (Dec 4–7)**
- **Demos:** a §6.5 demo (candidate 1 preferred, to show rather than tell "why Lean") and the ID mismatch, with **real gene IDs and real tx2gene mappings** and everything else synthetic. **Pass criteria:** the good twin passes, the bad twin fails, and the certificate lists the assumptions.
- Goal 2 clarified: the demo shows wrappers and Lean *using* the KB's information about datasets.
- **Polars only** (no pandas). **Splits:** a Polars filter on patient IDs.
- **Roles and ID systems (Decided, Dec 7).** Train/test need not be declared: the computation graph shows which data trains which model, and the study's **validation rules** (obligations in `study.toml`) say what is required: metrics to report, and requirements on the validation set. Metrics are checked against those rules. Each **ID system states the entity type it identifies** (`patient_id` → Person; `sample_id` → a specimen or scan), and **links between ID systems** (sample → person) are attached to the ID system. Validation rules name an **entity type**, not a column, so the grouping unit can be a person, family, site or cell line. A rule requires full **non-interference**, not just disjoint IDs. `patient_id` is declared at load if the KB doesn't already know it. Out-of-time validation is out of the prototype. Dates will need typing like IDs ("date of sample collection").
- **Threat model (Decided, Dec 10).** Epiform aims to catch accidental mistakes and oversights, not deliberate cheating.
- **Operations on ID columns (Decided, Dec 10; full wording in the spec, P9).** Rename/select/filter keep a column's ID type. Aggregations (e.g. `n_unique`) and predicates/orderings (`is_in`, `==`, sort) are allowed and never produce a key. Any other operation must be a **declared ID-to-ID mapping** that names the entity type its output identifies; otherwise it fails. A user-declared mapping is listed as an assumption on the certificate with a warning that it can't be formally verified. The **release follows the type through every mapping**; user mappings may not cross releases, while cross-release mappings published by the source (GENCODE/Ensembl) may be recorded in core. More robust verification of mappings (content digests and similar) is a later goal, logged in the spec.
- **Certificate labels (Decided, Dec 10).** The certificate keeps three things apart: facts proved in Lean, facts checked at runtime in this run, and assumptions.
- **Leakage properties for the demo** (whole-expression cancellation, splits judged at the rule's entity type, aggregations whose groups don't cross the split, direction) are in the spec, P13–P19.
- **Out of scope:** pandas, DataLad, the vector store, the UI, study-to-study imports and graduation, a REST layer.
- **Plain-Polars demo findings (Dec 7)** (`sketches/demo_examples_plain_polars.py`, `sketches/demo-coverage-notes.md`). The model calls go through `to_numpy()`, so the `Estimator` facade accepts `Frame`s and converts internally. The patient split `filter(~is_in(S))` / `filter(is_in(S))` is disjoint structurally, with no runtime check needed. Candidate 1 needs `over("patient_id")`, whose rule is candidate 2's per-patient narrowing rule. The cancellation was checked numerically (to 9e-16). Coverage: about a dozen DataFrame methods, about 15 expression nodes (including `filter` nested inside `over`), and scikit-learn `fit`/`predict_proba`/`roc_auc_score`. Caveat accepted by Jane: candidate 1's buggy twins don't inflate AUC on this data. Flawed methodology is a finding in itself, and a plainer, inflating leak example can be added later with the same machinery.
- **Demo data.** GENCODE files are downloaded at run time (public HTTPS, no account; release 19 is the hg19 one). The tx2gene map is derived from the GTF or transcript FASTA, and that derivation is itself recorded by Epiform.

**Runs (Decided, Dec 10)**
- **Session-style:** `run = ef.start()` ... `run.finish()`. Events are appended to the staging file as they happen, and a run with no `finish` is marked **unfinished**: it can be inspected but never integrated.
- **Content-addressed node IDs:** a node's ID is a hash of its operation, parameters (including seeds) and input IDs, so re-running an unchanged cell dedupes under set union. Unseeded randomness gets a fresh ID.
- **Dead branches are kept by default** (they can be evidence, e.g. repeated looks at the test set) and **can be pruned manually**; each prune is a recorded event with a reason.
- **The generator slices**: the pipeline definition in the study Lean contains only the ancestors of the outputs being certified. **Summary facts about the whole run graph**, dead branches included (e.g. how many times the test set was evaluated), are still computed over everything and passed to Lean as study facts, so rules about test-set reuse can see them (Decided, Dec 10).

**Project structure (Decided, Dec 10)**
- **Monorepo**, because the Lean core, the KB release and the generator move in lockstep. Example studies live in `examples/` for the prototype.
- **Python package organized by kind of object**, so adding a tool, model or statistical test is easy. Shared machinery sits beside the kinds:
```
python/epiform/
  engine/     ledger, set-union graph, templatizer, JSON-LD writer, ID minting
  kinds/      one per kind, versioned (e.g. polars_frame@2): ops.py (pure, typed) + facade.py
  kb/         store access, queries, changesets + renderer, releases
  generate/   KG → Study_<id>.lean
  verify/     Lean build, certificate written back
lean/Epiform/
  Core/       frames, expressions, dependency rules, ID types, merge laws
  Kinds/      mirrors python/kinds
kb/           seed/, changesets/, releases/
examples/     one study directory per demo
```
- **Parallel trees per language**, glued by a **kind manifest** (`kinds/<kind>@<version>.toml`: Python module, Lean namespace, KB identifiers, tool versions, covered operations), a **CI completeness check**, and a `epiform new-kind` **scaffold** command. A lint rule keeps `ops.py` free of facade and I/O imports. The tool version is part of a kind's identity.
- **Main pieces:** `Run`, `Frame` (eager Polars `DataFrame` only; no `LazyFrame` in the prototype), `Estimator` (`fit`/`transform`/`predict`), `Metric` (value + intended use), and `ef.load(release or path)`, which returns a `Frame` typed from the KB. The ledger and graph are immutable values in `engine/`.
- **Study directory:** `study.toml` (study ID, pinned core release, validation rules and obligations; **the source of truth for study rules**, with the study graph derived from it and its hash recorded), `notebooks/`, `staging/`, `lean/` (the generated file and the proof file), `.epiform/` (per-machine graph, git-ignored).
- **Lean depends on Mathlib**, which Jane counts as a selling point (candidate 1 needs ring algebra).

## 6. Worked checks (from the use-case walkthrough)

### 6.1 Reference mismatch (hg38 quant + hg19 tx2gene)

Gene-level aggregation is a join of expression data to the tx2gene map, then a groupby on gene. If the two ID columns have different types (GENCODE 38 vs. GENCODE 19 transcript IDs), the join is a type error. The types come from lineage (§5.3), so the join typing rule and tiered identification are two bricks that together form this check. Each brick is also usable elsewhere.

### 6.2 Patient-level leakage

**Approach (Decided direction):**

- Define a "derived-from" relation R over the objects of a pipeline P: `x R y` iff P uses x in computing y.
- R is the **smallest reflexive, transitive relation** satisfying a set of hand-written per-operation rules. Examples:
  - every row of `df` relates to `df.mean()`;
  - when dividing by a single-row frame, that row relates to every output row.
- The goal: show that no row whose `patient_id` matches a test patient is related to any row of the final training data, *without ever enumerating pairs*.
- ~~Reflexivity means a patient split across train and test is caught by the same relation.~~ **Corrected (Jane, Dec 3):** this is false when a patient has several rows. `train = df[:100]; test = df[100:]` splits a patient with rows 99–101 without those rows ever interacting, so R alone doesn't relate them. A second relation S, "same `patient_id`", is needed alongside R. Reflexivity only suffices when `patient_id` is a declared key (one row per patient), because S is then equality.
- **Checking it without reading rows (Open; suggested routes).** Lean can't know which rows share a patient without the data, so:
  - **Grouped splits by contract:** a split operation that groups by `patient_id` (e.g. scikit-learn's `GroupKFold`) carries a contract that no group crosses the split. That proves the S part structurally.
  - **Runtime check otherwise:** for a positional or random split, a runtime assertion that the train and test patient sets are disjoint is recorded as an empirical discharge, like other runtime diagnostics.
  - **Hard stop otherwise:** if neither is present, the split is a hard stop under strict defaults.
- Worked example: normalizing by column means before splitting makes every training row derive from every row of `df`, including rows from test patients. That is correctly flagged as a leak.

**Relation to non-interference.** Non-interference is the *property* (test data cannot affect training outputs). The derived-from relation is a *proof method* for it. SciCore's per-operation `AgreeOnPartition` rules have the same shape.

**R stays the default; the property is for exceptions (Leaning).** R is easier to reason about and remains the everyday method. It is conservative: if R finds no path, the property holds, but R can flag a script that is actually fine. In those cases a proof can go after the property directly (§6.5, candidate 1). Jane's concern, recorded here: moving to the more precise property must not make all leakage work harder. Whether both can coexist cheaply is something the prototype should find out.

**Leakage is reachability (Decided).** Build a graph with one node per object in the script, including objects inside containers, and an edge for each single computation step. The leakage question: is there a forward path from a row r of the initial data to a row s of the final training data, where r shares a `patient_id` with some test row t? The answer is yes or no, and any path means leakage. Every edge means the same thing, so labeling edges with provenance tokens adds nothing. R is plain reachability, and Epiform does not need provenance polynomials for this check.

**The graph is a recipe, not data (Decided; clarified Dec 3).** No per-row data ever enters Lean. Lean is given the rules for how such a graph *would* be built from the script's operations, and reasons about it schematically ("for every row i of this frame..."), the same way it can reason about the infinite graph of natural numbers and successors without constructing it. The graph is never materialized, and Lean never sees actual rows or patient IDs. Facts that do depend on the actual data (e.g. "the train and test patient sets are disjoint") enter as recorded runtime checks, not as rows.

**Known edge case: shape-only paths (Open, not blocking the prototype).** Some paths carry only shape information, such as a row count used to size an array. Jane sees no way for these to make a model look better than it is, so they should not invalidate a script. Handling them means telling at least two kinds of edges apart (value-carrying vs. shape-only). This needs resolving, but shouldn't block starting on the prototype.

**Open issues:**

- **Coverage (Decided).** Any operation without a specific rule gets the catch-all "everything in the output depends on everything in each input." A missing rule therefore causes a false alarm, never a false pass. Specific rules only narrow the catch-all.
- **False passes are the dangerous error (Decided).** With the catch-all in place, a false pass can still come from two places: a specific rule that is too generous (calling an operation row-wise when it is a cumulative sum, a rank, or a fill with the column mean), or an operation that never reaches the record (§5.4a). Every specific rule is a claim of the form "depends on no more than this," so these are the rules to prove first (§5.2). A rule like "the mean uses every row" says the same as the catch-all, and proving it adds no safety.
- **Objects that aren't rows** (gene lists from feature selection, fitted scalers, hyperparameters). Naively adding whole objects to R makes everything relate to everything, because "contains" gets mixed up with "computed from." *Suggested:* only elements are nodes (rows, list items, parameters), never containers, and R follows only the direction of computation. Granularity trades precision against the number of rules.
- **Control flow.** Data can influence results by deciding which path code takes (`if test_acc < 0.8: drop X`, early stopping, stratified splits), not only through arithmetic. R needs edges from the inputs of every data-dependent choice to everything produced under that choice, and rules about *which rows exist*, not just their values.

### 6.3 Multiple testing (20,000-gene differential expression)

- **Graded monad (Decided).** The count of unadjusted tests lives on the *computation*, as in SciCore's `Analysis n α`: each test adds to a running tab, sequencing adds tabs (`bind : M e α → (α → M f β) → M (e+f) β`), and publishing requires the tab to be settled by an adjustment. Because the tab records what the computation did, discarding p-values afterward can't shrink it. If the count were attached to the p-values themselves, filtering out the 19,995 non-hits would also discard their count, and cherry-picking would pass. That is why the monad was chosen.
- This is not specific to Bonferroni. Benjamini–Hochberg also depends on m, and typing the adjuster as `Vector RawPValue n → Vector AdjustedPValue n` forces it to receive the **whole family**, so you can't adjust only the hits.
- BH's own preconditions (independence or positive dependence) and filtering before testing are candidates for gray-zone warnings.
- **Families (Open; Suggested mechanism):** deciding which tests form a family is a scientific judgment that can't be automated in general. *Suggested:* index by counts per declared family (ℕ^F) instead of a single count. Each test names its family, adjustment zeroes one family, and the grouping becomes a recorded, auditable assumption. Some bad groupings can be flagged mechanically: the same hypothesis in two families, a family declared after p-values were seen, many tiny families.
- *Carried over:* separate exploratory and confirmatory modes.

### 6.4 Temporal leakage (study design)

Leakage can also come from *when* data were collected, which per-operation rules can't see.

- **Rule (Decided direction).** For a model that predicts a future event (a diagnosis, a treatment response) from data available now, the cohort should only include samples whose features were measured **before** the event, unless the features are known never to change over time.
- **Check.** When both dates are in the data, the script must contain a step that drops every row with `observation_date > event_date`, and nothing downstream may add rows back. An append or concat after the drop breaks the guarantee.
- **Missing dates.** When the dates aren't available, a manual override lets verification pass with an explicit warning that is persisted into the output.
- **Treatment response.** Patients who never received the treatment are excluded from the cohort.
- **Diagnosis prediction (Deferred).** Predicting *whether* an event occurs is survival-analysis territory and is deliberately out of scope this early. Treated as binary classification, it would need a time horizon and a rule for dropping short-censored cases. Those depend heavily on the situation, so they belong in study-specific obligations (§5.4), not in core rules.

### 6.5 Candidate demos where Lean changes the verdict

The simple cases in §6.2 can be caught by a script. These two candidates are meant to show something a script can't. Neither proof has been written yet.

**Candidate 1: a leak that cancels (preferred).**

- *Scenario.* Longitudinal data with several visits per patient. The script centers every feature on the global mean, computed over all rows before the split. It then computes each visit's change from that patient's baseline visit, splits by patient, and trains.
- *By the rules, this is a leak.* The global mean uses test rows, and every training row was centered with it. Any rule-following checker must flag it.
- *It is actually fine.* The features that reach the model are (x − m) − (baseline − m) = x − baseline. The global mean m cancels, so the features depend only on that patient's own rows.
- *What Lean does.* It proves the cancellation from "subtraction is subtraction" and concludes there is no leak. A dependency tracker sees only that m was used, never that it dropped out.
- *Buggy twin.* Drop the change-from-baseline step, or divide by the global standard deviation. Nothing cancels and the flag stands.
- *Caveats.* (1) This goes beyond R: the proof is about the property itself, so the prototype needs the property defined in Lean. (2) The cancellation is exact over real numbers and approximate in floating point. Jane's position: rounding error won't inflate performance, so this is stated honestly and not treated as a problem.

**Candidate 2: per-patient normalization (fallback).**

- *Scenario.* Normalize each feature by the patient's own mean, then split by patient. The catch-all flags it because a mean was taken before the split. The narrowing rule says each output row depends only on rows from the same patient, and with a patient-grouped split that gives no leak.
- *Buggy twin.* Normalize within batch or site, where groups cross patients. That correctly flags.
- *Limit.* The proof uses Mathlib's machinery for sums but no real mathematical fact. It shows a narrowing rule can be proved, not that mathematics changed the verdict.

Use candidate 2 if going after the property directly proves too difficult.

## 7. Ledger of borrowed ideas

| From | Idea | Status in Epiform |
| --- | --- | --- |
| SciCore | Lean 4 as methodological compiler; `opaque` + `axiom` tool contracts | Core |
| SciCore | Leakage as non-interference (`AgreeOnPartition`) | Property; proved via the derived-from relation (§6.2) |
| SciCore | Typed reference builds and coordinates | Generalized to typed joins + one type per ID version |
| SciCore | Statistical preconditions as typeclasses with structural or empirical witnesses | Carried over; empirical witnesses produce warnings |
| SciCore | Graded monad for multiple testing | Decided; possibly extended to per-family counts |
| SciCore | Ontologies compiled to Lean (OBO, LinkML, OWL 2 EL) | Carried over, not discussed |
| SciCore | Axiom whitelist gate; Assumption & Provenance Certificate | Core |
| SciCore | Polars plan capture; domain errors; LLM self-repair | Plan capture dropped (Dec 4) in favor of the Python library's record (§5.4a, §5.5) |
| Sheaf | Fingerprint inference of build/release | Tier 3 of identification |
| Sheaf | Dataset cards + MCP ("Context7 for data") | Core (§5.3); "card" retired as a term |
| Sheaf | Identifier resolution that reports ambiguity | Reflected in "report a range, don't guess" |
| Sheaf | Tools as typed operations (EDAM, bio.tools) | Prior work for information about tools (§5.3a) |
| Warrant | LLM emits JSON only, never Lean | Not adopted as stated. Current design (Dec 10–11): study Lean is generated from the KB, and an LLM writes only proofs that tactics can't finish (§5.5) |
| Warrant | Precise statement of what a guarantee covers | Spirit adopted via certificates |
| Warrant | Explicit context transfers; evidence arguments | The "arguments" leg (§3); Toulmin schema is Leaning, checking not worked through |
| Warrant / companion doc | Semiring provenance (ℕ[X]) | Used for risk profiles and salvageability (§5.6); not used for leakage (§6.2) |
| Warrant | Human-owned rules, added only when justified | Not discussed |
| Companion doc | Toulmin roles as argument schema | Leaning (§3, §5.1) |
| Companion doc | Unsupported vs. falsified | Decided (§5.6) |
| Companion doc | Probability / derivatives via provenance | Rejected as stated (not a homomorphism); replaced by bounds or knowledge compilation (§5.6) |
| Companion doc | Graded semimodule counts on p-values | Rejected in favor of the graded monad (§6.3) |
| Companion doc | R as provenance algebra (RPQ over the computation graph) | Dropped; leakage is reachability (§6.2) |
| Companion doc | Operator-algebra dictionary, Fell bundles | Parked until a prototype exists (§4) |
| TorchDynamo | Guards and graph breaks | Interim faithfulness mitigation (§5.5) |

Not carried forward for now: Sheaf's categorical engine (ologs, CQL, chase, allegory rewriting) as an implementation framework, consistent with the guiding-light stance. Also Sheaf's playground, hosted notebooks and federation, which are long-horizon items that haven't been discussed.

## 8. Open questions

1. Who writes axioms (KG-generated vs. by hand vs. LLM), per kind of axiom.
2. Who has the standing to mark an axiom falsified, and what the dispute process looks like.
3. How study results become reusable: graduation, imports, or citation by statement. Do file-specific assumptions travel with a graduated result?
4. How the leakage graph covers objects that aren't rows, and at what granularity.
5. How Epiform sees control flow (implicit flows) that a record of one run misses (not blocking the prototype).
6. How shape-only paths are told apart from value-carrying ones in the leakage graph (known edge case; not blocking).
7. How to check that the wrappers' record and the generated Lean describe the script faithfully, beyond the interim mitigations (§5.5). (Until Dec 11 this item was about LLM-formalized code, which no longer exists in the design.)
8. How test families are declared and checked.
9. Status of legacy public data that exists only with unversioned IDs and can't be re-downloaded in versioned form.
10. How checking works on the Toulmin argument schema (the "arguments from evidence" leg).
11. Whether Epiform needs numeric confidence (bounds or knowledge compilation), or only audit status and warnings.
12. Long-term module boundaries: what belongs in the core hub.
13. How each implementation (Polars, pandas, R, SQL) maps onto the core table operations, given their semantic differences.
14. How Epiform captures what a shell pipeline, R script or SQL query actually did, beyond the Polars route.
15. How Epiform detects which tool version actually ran (needed for the uncovered-version warning, §5.3a).
16. What an "escape" from a wrapper means for a check, and how the record marks it (§5.4a).
17. Whether R as the default method and direct proofs of the property can coexist without making everyday leakage work harder (§6.2, §6.5).
18. How Epiform's effectiveness would be measured. Astera's Open Science text asks for efforts that put outputs to work in real research and gauge their effectiveness.
19. ~~The concrete KG structure~~ Settled Dec 7 (§5.9). Remaining: IRI minting, left for the spec.
20. ~~Roles~~ Settled Dec 7 (§5.9): entity-typed ID systems, sample→person links, validation rules as obligations. Remaining: typing dates.
21. How the Python merge is tied to its Lean definition beyond differential tests (§5.9).
22. Detecting mutations that bypass wrappers, beyond views and fingerprints (§5.9). (Read-only NumPy views and state fingerprints are suggested and still pending.)
23. How reuse avoids waiting for a core release, given that study-to-study imports are deferred (§5.9).
24. A cancelling-leak demo whose buggy twin actually inflates performance (one attempt with class-conditional centering deflated instead).

## 9. What I could not verify

- **Checked Dec 3 on Polars 2.2.0:** `explain()` gives a complete text plan for a lazy pipeline. `LazyFrame.serialize(format="json")` works but is deprecated, and `explain(format="json")` returned text, not JSON. Eager operations such as `df[:100]` have no plan. So there is no stable machine-readable plan format today. Substrait export was not tested.
- The prior-art claims in the source documents: LeakageDetector's ~68% recall, FormalSLT/AI4SLT (ICML 2026), SeQLean (NeurIPS 2026), Sheaf's claim about Biolink's scope.
- **Checked Dec 3 on astera.org/residency:** the Spring 2027 deadline is January 7, 2027. The Open Science track is headed "Research outputs for machine use". The linked applications page (fit criteria, required materials) was not read.
- From memory, not re-checked: why Mathlib chose a monorepo, Mathlib's `Archive` folder, OBO Foundry's organization, and the references Goguen–Meseguer (1982), Green–Karvounarakis–Tannen (2007), Volpano–Smith, Denning, and Bourgon et al. (2010).
- How much identifier overlap adjacent GENCODE/Ensembl releases have, and whether Lean 4 attributes are the right vehicle for stable axiom IDs.
- Salmon's output-subset-of-index behavior in edge cases (e.g. decoy-aware indices).
- From memory, not re-checked: the knowledge-compilation facts (OBDD/d-DNNF definitions, #P-hardness, how ProbLog and Scallop work), the Amsterdamer–Deutch–Tannen limits on aggregates, and how TorchDynamo's guards and graph breaks behave.
- No prior-art search was run on leakage-as-reachability. Taint analysis and information-flow type systems are likely prior art.
- Whether a thin tracing wrapper around Polars can record enough, and at acceptable cost, to build the Lean model.
- Neither candidate proof in §6.5 was written or compiled. "One algebra lemma" for candidate 1 is an estimate. How common the global-centering-then-change-from-baseline pattern is in real pipelines was not checked.
- The Python sketch covers four hand-written cases with five kinds of operation. It was not tested on joins, concatenation, cross-validation loops or a real pipeline.
- Whether wrapping scikit-learn, PyTorch, XGBoost and Polars objects is practical was not tested. A prior-art scan was run Dec 5 (licences and releases checked for prov, rocrate, noWorkflow, DataLad, pandera; mlinspect's activity, LineaPy's status, Hamilton and MLflow not confirmed). None of the libraries was installed or tried.
- Whether a Lean library for reasoning about floating point exists under the name Jane mentioned ("FloatLib") was not checked. The standard-deviation divisor defaults in §5.2 are from memory.
- From memory, not re-checked: the semantic differences listed in §5.2 (null-key matching in pandas vs. SQL joins, pandas index alignment), and Substrait's current scope and adoption as a cross-engine relational plan format.
- **Added Dec 4–7.** Checked: Oxigraph 0.5.12 is Apache-2.0/MIT with RDF 1.2 behind a flag; RDF 1.2 Concepts was a Candidate Recommendation (Apr 2026); Kuzu was archived (Oct 2025); Memgraph is BSL and FalkorDB SSPL (from a vendor blog); Oxigraph's JSON-LD parser emits named graphs (source read, packaging in pyoxigraph not checked); DVC was acquired by lakeFS (Nov 2025). From memory: Neo4j Community's limits beyond the one-database limit (which Jane confirmed), what neosemantics can do, SHACL severity details, SPARQL 1.2 path support, Polars' expression-introspection API and its stability, how slowly Lean elaborates large `Finset` literals, and how NumPy treats an exception raised in `__array__`. None of the Lean sketches was type-checked.
- **Added Dec 10.** GENCODE releases are public direct downloads (from the GENCODE release page). This cloud session couldn't reach `ftp.ebi.ac.uk` to test them, and the FASTA header format is from memory. From memory, not checked: Mathlib's setup time and cache, Lake's source-root rules, and `import-linter`-style enforcement of the `ops.py` lint rule.
