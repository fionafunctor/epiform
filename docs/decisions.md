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

## 2026-12-14 to 2026-12-16: phase 0 risk tests

Findings: `docs/findings/phase0-risk-tests.md`. All three risks came back as "the design works", with conditions.

- **Polars capture.** `expr.meta.serialize(format="json")` gives a structured tree that tells sum from mean. The format is documented as unstable across Polars versions, so the record stores the Polars version. List literals serialize as opaque bytes.
- **No `ef.col` wrapper** (Jane, Dec 16). Polars' own expressions stay the thing captured, as already decided. Lists inside expressions are recorded as a hash and a size, which opaque bytes allow; what kind of entity a list held can be inferred from context.
- **Graph store.** pyoxigraph loads JSON-LD into named graphs. Three rules for the record writer follow: terms whose values are links are declared with `@type: @id`; every node gets its own identifier (no blank nodes); the `@context` is written inline, never fetched from a URL.
- **GENCODE.** Both files download and match the published checksums. The downloader needs retries, because the server refuses bursts of connections. Every transcript row carries a gene ID and a transcript ID; transcript IDs are unique and each maps to one gene. Release 38 has 159 IDs ending in `_PAR_Y`. The gene-type vocabulary differs between releases.

## 2026-12-16 to 2026-12-17: Lean core

- **Lean core v0 merged** (pull request 1), reviewed by Jane.
- **Which rows exist is part of a table's type** (`Table K V dom den`). A filter leaves the meaning alone and shrinks the domain.
- **Certified means agreement on the rows that exist** (Jane, Dec 17). Spec M3 amended to match.
- **Group sums are written over sets** (`∑ᶠ`, `Set.ncard`), not over filtered finite sets. The filtered form carries decidability instances that stop a correct theorem from applying to a pipeline's computed meaning.
- **`lookupJoin` models an inner join.** How a Polars left join maps to it is still to be settled in the interface contracts.
- **Layers** (Jane, Dec 17): `Core/` (tables, verdicts; no science), `Quantity/` (domain-free quantities), `Domain/` (a field's names for them), `Source/` (one database's ID systems and files). A layer imports only the layers before it. This honours the Dec 2 rule that core never imports domains.
- **Entity versus reference.** A physical entity is kept distinct from the reference it is matched to, following Reactome's physical entity / reference entity split. Jane wants Reactome's data model used as a source of modelling conventions.
- **TPM is relative abundance under RNA names.** The sum and mean theorems are proved once for entities matched to references, grouped by any map.
- **Parked:** a taxonomy of reference sequences (DNA, RNA, gene product); a single canonical entity pointing to several IDs.

## 2026-12-17: standing practices (Jane)

- **Import rule.** Checked automatically, and a violation fails the build, "unless/until we have a situation where we need to bypass this rule". The check arrives with CI.
- **Outside terms.** A domain definition's comment names the outside term it corresponds to, written for a human reader. The machine-followable link lives in the knowledge graph, once that exists.
- **Readers.** For the foreseeable future the conventions are read by Jane and by coding models.
- **When to generalize.** Jane: "Define concepts from the beginning in the most general way that still gets the job done, but don't build taxonomies until we have at least two leaves for them" (viewing a taxonomy as a tree).
- **Generality rule, working version** (Jane, Dec 17, replacing the wording above as the operative rule; to be refined against the next few additions). Generalize by removing, never by adding: state each definition and theorem with only the assumptions it actually uses; add no parameter, class or layer that nothing currently uses; keep a named concrete version wherever a domain reader will meet the concept; no taxonomy until it has two leaves. Checks: the concrete case is one line; nothing got longer; every definition has a current user. Jane on why a rule is hard: too concrete means reinventing the wheel with every feature, too abstract is harder to reason about and tempts abstraction for its own sake. Known weak spot: design choices with no proof to consult still need judgement.

## 2026-12-17 to 2026-12-18: joins and the GTF loader (Jane)

- **Left join in Lean.** The record keeps `how="left"` as the user wrote it. Lean defines what a left join produces, proves it coincides with the inner join when every left key is found on the right, and offers a `leftJoin` usable only where that coverage is established. Jane: a left join should not be "silently" logged as an inner join. "The right key is distinct and non-null" is what being keyed by that column means in the encoding, backed at run time by P2.
- **Coverage by typing only, for now.** `leftJoin` is accepted when coverage follows from the types (a GTF has a row for every ID of its release). Feeding a run-time coverage count in as a recorded fact is a later step.
- **GTF loader.** `parse_gtf(file, features=None, keep_cols=None)`, general purpose, returning what is needed in one step so Lean does not reason about an intermediate wide frame. For the prototype only the demo's combination (transcript features; `transcript_id` and `gene_id`) has a Lean meaning. Other combinations wait until after the prototype.
- **Left join merged** (pull request 2), reviewed by Jane, Dec 18.
- **Small automatic per-step proofs are fine** (Jane, Dec 18). "The point of M2 is to automate as much as possible to minimize the reliance on hand/llm-written proofs." A side condition discharged by a fixed tactic at a step is within M2.
- **One loader per file type** (Jane, Dec 18), replacing the single `ef.load`: an expanding set of `ef.load_<filetype>` functions, starting with `ef.load_gtf`. Reason: users will want to pass type-specific arguments, and a single loader would hide those behind `*args`/`**kwargs`, so they would have to hunt for the function that really takes them. Per-type loaders can document their arguments in their own docstrings. `ef.load_gtf(file, features=None, keep_cols=None)` is the `parse_gtf` described above.
- **Quantification file** (Jane, Dec 18): parquet, loaded by `ef.load_parquet`, which records the load as `ef.load` was to, attaches a meaning chosen by the user, and wraps `polars.read_parquet`.
- **`DfMeaning`** (Jane, Dec 18): a dataclass stating what a table means: the predefined meaning (only `TxQuant` and the gene-level goal for now), the release, which column fills which role, and completeness claims. Passed to the loader as one argument. Users defining new meanings from Python, translated to Lean automatically, is an idea for after the prototype.
- **Declared now, checked later** (Jane, Dec 18). The release and the completeness of the quantification table are declared by the user and listed on the certificate as user-declared assumptions. Without a completeness claim the sum is not certified. The later check compares the file's IDs with an ID-set fingerprint per release held in the knowledge base (the Dec 1 lineage design); it needs no gene map, because completeness is about the release's transcripts.
- **No `study.toml` in the prototype** (Jane, Dec 18). All meanings, including the goal, are attached in the notebook, so the whole story is visible there, and findings outside the initial design can still become outputs. A meaning claim is provable or not whenever it is made, so declaring it late gains nothing. `study.toml` returns with rules whose timing matters. Supporting both routes is the long-term aim. Spec amended.

- **Run start and end** (Jane, Dec 18): `run = ef.start(study=..., core=...)` and `run.finish()`, with the study id and core release as arguments, in place of a separate `ef.Study(...)` object.
- **Draft golden files, accepted points** (Jane, Dec 18): IRIs use `urn:epiform:...`; run-time checks the proof does not use (P2, P3) still appear on the certificate, marked as not used; the generated Lean file has one definition per recorded table.
- **Recorded expressions** (Jane, Dec 18): the record keeps a reduced form in a vocabulary Epiform owns, which the generator reads, and Polars' own serialized tree, kept for auditing and debugging. Epiform tracks which Polars versions the translation is known to work on, keeps a minimum version in the dependencies, and treats newer, unknown versions specially (warning or stronger: open).
- **Rows covered on the certificate** (Jane, Dec 18): both the Lean predicate and an English description from a template, for readers with different needs.
- **Acceptance tests use the real GENCODE GTF** (Jane, Dec 18).
- **Data folder** (Jane, Dec 18): each study has a data folder for custom datasets and downloaded canonical files, kept out of git. Per study to start; sharing downloads across studies on one machine (dvc or similar) is for later.
- **Unknown Polars version means uncertified** (Jane, Dec 18). If a run uses a Polars version the translation is not known to work on, its outputs are left uncertified. A user bypass that adds an assumption to the certificate is for after the prototype, with user customizations and overrides. "Known to work" means the translation code is covered, on that version, by a robust set of unit and property tests.
- **Synthetic quant file** (Jane, Dec 18): a small cohort of 5 to 10 samples, not kept in git. A script with fixed seeds generates it deterministically into the study's data folder after a fresh pull; later runs use the copy in the data folder.
- **Golden files are tied to the locked Polars version** (Jane, Dec 18). The run record stores the Polars version and Polars' raw expression tree, and the quant file's bytes depend on the parquet writer, so a Polars upgrade is a deliberate step: regenerate the golden files and review the diff. No git LFS. Each sample's synthetic values add up to one million.
- **Dependencies** (Jane, Dec 18): `polars==2.2.0` and `pyoxigraph==0.5.14` added, both pinned exactly.
- **What a node ID hashes** (Jane, Dec 18). Only the reduced form of an expression goes into the hash, not Polars' raw tree: "the reduced form should be sufficient to catch changes in the pipeline." A meaning attached at a load goes into the hash, because a different meaning changes the Lean downstream. A run is not a fingerprint of content; it is named by the user or by a random adjective-noun pair (for example `flying-zebra`).
- **Run names** (Jane, Dec 18). `ef.start` takes an optional `name`. A name that already has a record in the study is an error when the user gave it and is redrawn when it was generated. No overwrite: every run keeps its own named graph, which is also what lets reruns be counted later (for multiple-testing checks). A run's IRI is scoped under its study: `urn:epiform:run:<study>:<name>`. Numbered attempts under one name can be added later without changing existing records.
- **Deferred past the demo** (Jane, Dec 18): a study-level UUID with a separate display name; an overwrite flag; a seed for generated names (dropped: a seed that reproduces a name is a user-given name).
- **Rows covered on the certificate, for the demo** (Jane, Dec 18): the Lean predicate only. The English template is worked out later.
- **Golden files for case A1 approved** (Jane, Dec 18): `examples/tx2gene/golden/a1/`.
- **Nested pairs now, indexed families later** (Jane, Dec 19). Keys and values stay nested binary products in the prototype. Long term Jane prefers products as indexed families of projections, indexed by column names. The record and the interface speak in column names, so the later switch stays on the Lean side.
- **Column shapes** (Dec 19). Jane's picture: a table's columns map into the index sets of its key and value products, and a column names a projection. The general rules built on it (shape as a binary tree of column names; rules for the left join and the group-by) were proposed by Claude at Jane's request and accepted with `docs/interfaces.md`.
- **Interface document approved** (Jane, Dec 19): `docs/interfaces.md`. The golden A1 Lean file now writes its key and value functions in the form the rules produce (`fun k => k.2`, `fun v => v.1`), approved by Jane.
- **Proof file when the goal cannot be proved** (Jane, Dec 19): it leaves the goal unproved and proves a second theorem saying where the output agrees with the claim. Spec P12 amended. The verdict word for this case is under discussion ("refuted" does not feel right to Jane: the claim cannot be proved without more information about the data, which is different from being shown false and from a proof not being found).
- **Verdict words** (Jane, Dec 19). "Refuted" is retired. *Contingent*: the claim cannot be proved without more information about the data (the mean). *Falsified*: the claim is shown to be false. With *certified* and *undetermined* that makes four verdicts; a generated file that does not type-check is a failure, not a verdict. Spec M5, M9, M10 and case A2 amended. This supersedes the "Verdicts" line near the top of this log. The Lean core's `Refutes` was renamed `Falsifies` with Jane's approval (Dec 19).
- **Golden files for A2 and A3 approved** (Jane, Dec 19): `examples/tx2gene/golden/a2/`, `a3/`.
- **M10 readings confirmed** (Jane, Dec 19): a condition that is checked on the data and fails gives *falsified*; a known-wrong result that is only a counterexample gives *contingent* with no condition.
- **Certificate facts come from Lean, not from comments** (Jane, Dec 19). Formatted comments in the proof file were rejected as fragile. After compiling, Lean reports each proved statement's shape (which gives the verdict), the condition as it prints it, and the labelled library theorems the proof uses. Labels (`meaning_theorem`, `known_wrong`) are declared in `Core/Tags.lean` (Jane: "Core seems appropriate"). The list explains a verdict and does not vouch for it; it can be empty. M3 amended. Tested first in a scratch spike (`docs/findings/proof-inspection-spike.md`).
- **Proof authorship** (Jane, Dec 19): left out of the demo's certificates; it belongs in the knowledge graph eventually.
- **Condition in words** (Jane, Dec 19): left out of the demo's certificate, which shows the condition as Lean prints it and names the known-wrong theorem. Later the words are stored with the theorem in the knowledge base. The line naming a theorem that shows the condition can fail is removed for the same reason: it had no defined source.
- **Trusted sources are validated once** (Jane, Dec 20). Properties of a canonical file (unique IDs, versions present, one gene per transcript) are verified when the file is added to core as a trusted source. A later download that matches the checksum has them. Core also takes the ID sets from the file at that point. No run-time check repeats this for an identified file; the two join checks stay in the demo's records as they are.
- **Declared meanings are checked when attached** (Jane, Dec 20). The claim that a column holds release 38 transcript IDs is checked in `ef.load_parquet`: every ID is in core's set, no key repeats, and a completeness claim holds. A failure is an error at load. The generated Lean's load guarantee is therefore only written after the checks passed, which is how Jane pictured checks from the start: "the check adds information to the generated lean that can later be used in proofs." Replaces "declared now, checked later" for release and completeness.
- **Release mismatch and "why Lean"** (Jane, Dec 20): "catching the type mismatch was always the weakest argument for Lean"; the mean is the stronger one. With ID sets taken from core, case A3 still fails at the join in Lean.
- **Sets as building blocks for meanings** (Jane's idea, Dec 20; after the prototype). The library would have a finite-set class with a predefined instance for each Lean type in core that stands for a finite set. An instance knows its Lean type (and so its release) and gets its elements from the knowledge graph. Meanings are built from these blocks, so users can "create new meanings on the fly that could be part of the generated lean code instead of having to select a predefined table meaning from the core." Sets that are not enumerated (a study's samples) are supported without the checks; or such a set is defined as the values that appear. In the prototype the same information sits in an internal per-kind entry, reached through `kind` and `release`.
- **Unspecified domain** (Jane, Dec 20; after the prototype). A table that is not complete need not be an error: its domain can be left as an unspecified predicate in the generated Lean. The sum is then provable only for the (sample, gene) pairs whose transcripts are all present. In the prototype a failed completeness claim is an error.
- **P4 deferred, I3 reduced, I5 moved to onboarding** (Jane, Dec 20, with the simplified version). Open: where the library finds the trusted file on disk (Claude's working choice: the study's data folder, with an error naming the file when it is absent).

- **Pull request 10 approved** (Jane, Dec 20): the Dec 20 spec amendment, property P20, the checks made at load with their order and error names, the certificate's `licenses` field, and the updated golden files for A1 to A3.
- **Terms in core** (Jane, Dec 20, after the vocabulary review in `docs/prior-art/vocabularies.md`): outside data vocabularies may be useful for datasets and files; transcripts, expression and the "meaning" concept need Epiform's own terms.
- **Docstrings** (Jane, Dec 20): NumPy style throughout; the rule is in `AGENTS.md`.
- **Core's format** (Jane, Dec 20): one named graph per release, written by a seed script as sorted N-Quads (confirming Dec 10). The seed script is where onboarding happens.
- **Kinds are read from core at run time** (Jane, Dec 20), once at the start of a run, into typed and validated values.
- **ID sets are recipes** (Jane, Dec 20): core holds where to read the IDs, how many there are and a fingerprint, not the IDs. "I see a future where we support many id systems for many different things and not all users will need all of those ids enumerated in the graph."
- **Loaders, working choices** (Claude, Dec 21, proposed with the loaders; not yet confirmed by Jane). `ef.load_gtf` on a file whose checksum core does not know raises `ef.UnidentifiedFileError`; a combination of `features` and `keep_cols` that core gives no meaning for raises `ef.UncoveredLoadError` (the fallback that wraps and marks a table as uncovered is not built). A meaning whose kind or roles core does not have raises `ef.MeaningError`. Whether an ID column must carry versions is stated on the ID system's entry in core (`idsCarryVersion`). The trusted file behind an ID set is read from the study's `data` folder under its published name; if it is absent or changed, `ef.TrustedFileError`. `run.finish()` comes with the record writer.
