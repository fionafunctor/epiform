# Interface contracts

Status: approved (2026-12-19, by Jane). Change it only with the maintainer's approval.

This document fixes the shapes that pass between the parts of the prototype:

    notebook  →  wrappers  →  run record  →  generator  →  Lean files  →  certificate

It is written from the approved golden files in `examples/tx2gene/golden/`
and from `docs/decisions.md`. Where this document and the golden files
disagree, the golden files win. Where this document and the spec disagree, the
spec wins.

Each item is marked:

* **Decided**: settled by the maintainer (see `docs/decisions.md`).
* **Golden**: not discussed on its own, but fixed by an approved golden file.
* **Proposed**: written here for the first time; accepted with this document
  on 2026-12-19, and the first candidates for revision when code meets them.
* **Open**: not settled. Do not build on a guess; ask.

## 1. Names (IRIs)

| Thing | IRI | Status |
| --- | --- | --- |
| Vocabulary term | `urn:epiform:vocab:<term>` | Decided |
| Core release | `urn:epiform:core:<release>` | Golden |
| Dataset known to core | `urn:epiform:core:<release>:dataset:<slug>` | Golden |
| Run (also the name of its graph) | `urn:epiform:run:<study>:<name>` | Decided |
| Study (the name of its graph in the store) | `urn:epiform:study:<study>` | Proposed (Dec 24) |
| File | `urn:epiform:file:sha256:<sha256 of the bytes>` | Golden |
| Operation | `urn:epiform:op:<hash>` | Decided |
| Table | `urn:epiform:table:<hash of the operation that made it>` | Decided |
| Meaning | `urn:epiform:meaning:<hash>` | Golden |
| Run-time check | `urn:epiform:check:<hash>` | Golden |
| ID set in core | `urn:epiform:core:<release>:idset:<slug>` | Proposed (Dec 20) |
| Claim | `urn:epiform:claim:<hash>` | Golden |
| Software | `urn:epiform:software:<name>:<version>` | Golden |

PROV-O terms (`http://www.w3.org/ns/prov#`) are used for `used` and
`wasGeneratedBy`. (Decided, Dec 7.)

## 2. Node IDs

**Decided.** IDs are fingerprints of content, so the same step on the same
inputs has the same ID in every run.

A hash is the SHA-256, in lowercase hex, of a canonical JSON text: keys sorted,
separators `,` and `:` with no whitespace, non-ASCII characters written as
themselves, encoded as UTF-8. `examples/tx2gene/golden/a1/node_ids.py` is the
runnable statement of this section.

| Node | Object that is hashed | Status |
| --- | --- | --- |
| Meaning | its `kind`, `release`, `roles`, and `complete` when stated | Golden |
| Operation | `{"op", "params", "inputs"}`, plus `"meaning"` for a load | Decided |
| Table | nothing of its own; it takes its operation's hash | Decided |
| Check | `{"about": <operation IRI>, "check", "params"}` | Golden |
| Claim | `{"table": <table IRI>, "meaning": <meaning IRI>}` | Golden |

Rules:

* `params` is the **reduced form** only (section 4). Polars' raw expression
  tree is never hashed. (Decided.)
* `inputs` maps a role to an IRI: `{"file": ...}` for a load, `{"left": ...,
  "right": ...}` for a join, `{"table": ...}` otherwise. (Golden.)
* A load hashes the IRI of the meaning attached to its output, whether the
  user declared it or the knowledge base supplied it. (Decided for
  user-declared meanings; Proposed for knowledge-base meanings.)
* Nothing about where the call sits in the notebook (cell, line, variable
  name) is hashed. (Spec P5.)
* A run is not a fingerprint. Its name is given by the user or drawn as a
  random adjective-noun pair. A user-given name that already has a record in
  the study is an error; a drawn one is redrawn. Records are never
  overwritten. (Decided.)

## 3. The run record

**Decided.** One JSON-LD file per run, holding one named graph whose name is
the run's IRI. The context is inline. Every node has an `@id`; there are no
blank nodes. Every term whose value is a link is declared with
`"@type": "@id"`. Structured values (`params`, `columns`, `roles`,
`polarsExpr`) are JSON literals (`"@type": "@json"`).

The golden file `run.jsonld` is the reference for the context and for every
shape below. Events are appended as they happen; a run whose record has no
`status: "finished"` is unfinished and is never integrated. (Decided, Dec 10.)

### Node shapes

| Type | Required properties | Notes |
| --- | --- | --- |
| `Run` | `runName`, `study`, `core`, `status`, `software` | `software` lists Epiform and Polars with versions. |
| `File` | `fileName`, `sha256`, `sizeBytes` | When identified: `identifiedAs`, `identificationTier`. No path. |
| `Operation` | `inRun`, `op`, `params`, and its inputs | Inputs: `used` (one file or table), or `left` and `right`. An expression step also has `polarsExpr`. |
| `Table` | `generatedBy`, `columns` | When it has a meaning: `meaning`, `meaningSource` (`knowledge-base` or `user-declared`). |
| `Meaning` | `kind`, `release`, `roles` | `complete` when claimed. |
| `Check` | `about`, `property`, `check`, `result`, `count` | `params` when the check has settings. `count` is the number of offending values. |
| `Claim` | `inRun`, `table`, `meaning` | The user's statement of what an output means. |

All of these are **Golden**.

No data values, file paths or row contents appear in a record. Counts appear
only on checks. (Decided: local paths never enter shared graphs; Lean never
sees data.)

**Open.** How a literal list in an expression is recorded (decided in
principle: its hash and size; no shape yet, since A1 has none). How an
uncovered call is recorded (spec P10).

**Decided (Jane, Dec 21).** Two things hold for a record on disk.

*Whole steps only.* A step's nodes are computed first and recorded together,
or not at all; a node is written with all of its properties. The file is
replaced by a rename of a completely written file, so at every moment it is
a whole record.

*Unfinished records are marked and kept.* While a run has not finished, its
record is `runs/<name>/record.<start time>.jsonld.unfinished` (start time in UTC,
for example `20261222T065526123456Z`), with `status: "started"`.
`run.finish()` sets `status: "finished"` and the record becomes
`runs/<name>/record.jsonld`. A run that stops on an error (cases I4, I6) leaves
its `.unfinished` file, holding what was recorded before the error. A later
run of the same name does not replace it; it stays until someone deletes it,
so that the steps it tried can later be counted (multiple testing). A
finished record is never replaced, and its name cannot be reused.

### Integration into the store (Proposed Dec 24, minimal form for the demo)

`epiform.kb.store.integrate(study_dir, name)` loads a finished record into a
pyoxigraph store at `<study>/.epiform/store` (local to a machine, out of
git). The store holds one graph per core release, one per run (named by the
run) and the study graph, which gains two statements per accepted run:
`<study> acceptedRun <run>` and `<run> recordSha256 "<hex>"` (Decided Dec 7:
the study graph records the accepted run and its hash). The record is read
back and its identifiers recomputed before anything is stored. An unfinished
record is never integrated. The same record again changes nothing; a
different record under an accepted run's identifier is refused. The record
files and core's release files stay the source: the store can be rebuilt from
them, and the generator reads the record file, not the store.

**Open.** Every attempt under one name has the same run identifier, and so
the same graph name. Telling attempts apart once they are loaded into a
store needs something more than the file name.

A written record is compared with a golden one by its statements, not by its
bytes: the golden files are laid out by hand.

## 4. Operations: notebook call, reduced form, Lean

The reduced form is Epiform's own vocabulary for a step. The wrapper produces
it at record time from the call and from Polars' serialized expression. A step
the wrapper cannot reduce is an uncovered operation. The generator reads only
the reduced form. (Decided.)

The translation is known to work on a Polars version when that version passes
its unit and property tests. A run on any other version is left uncertified.
(Decided.) The prototype's only known version is 2.2.0.

| Notebook call | `op` | `params` | Lean | Status |
| --- | --- | --- | --- | --- |
| `run.load_gtf(f, features=["transcript"], keep_cols=["transcript_id", "gene_id"])` | `load_gtf` | `features`, `keep_cols` | `gtf.transcripts`, with `gtf : G.Gtf r` | Decided |
| `run.load_parquet(f, meaning=DfMeaning(kind="TxQuant", ...))` | `load_parquet` | `{}` | a hypothesis `quant : TxQuant W` | Decided |
| `a.join(b, left_on=, right_on=, how="left")` | `join` | `how`, `left_on`, `right_on` | `a.leftJoin key b` | Decided |
| `a.join(..., how="inner")` | `join` | as above | `a.lookupJoin key b` | Proposed (no golden file) |
| `a.group_by(cols).agg(pl.col(c).sum())` | `group_by_agg` | `by`, `aggs: [{output, function: "sum", column}]` | `a.groupSum key val` | Decided |
| the same with `.mean()` | `group_by_agg` | `function: "mean"` | `a.groupMean key val` | Golden (case A2) |
| `a.with_columns(pl.col(c).log1p())`, `c` a value column | `with_columns` | `exprs: [{output, function: "log1p", column}]` | `a.mapValues f`, with `f` applying `Real.log (1 + (· : ℝ))` to `c` and keeping the other value columns | Proposed Dec 26 (case A4) |

Any other `load_gtf` arguments, any other meaning kind, and any other call
have no Lean translation in the prototype. (Decided: only the demo's
combinations.)

### How `key` and `val` are derived (Proposed Dec 19, accepted with this document)

Lean's tables have a key type and a value type, each a product. The notebook
speaks of column names. The link between them is a **shape**: for each table,
where each column sits in the key or in the value.

**Shape.** A shape is a binary tree whose leaves are column names. A table has
a key shape and a value shape. A list of columns `[c1, ..., cn]` as a shape
means `c1` paired with the shape of the rest (so it matches Lean's
`A × B × C`, which is `A × (B × C)`).

**Projection.** A column's projection is the walk from the root of its shape to
its leaf, written `.1` for left and `.2` for right, applied to `k` if the
column is in the key shape and to `v` if it is in the value shape. A column
that is the whole shape has the empty walk (`k` or `v` itself).

**Loaded tables.** The shape comes from the meaning's kind and its roles:

| `kind` | Key shape | Value shape |
| --- | --- | --- |
| `TxQuant` | `[sample, transcript]` | `value` |
| `GencodeTranscriptToGene` | `transcript` | `gene` |

(each role standing for the column name the meaning gives it).

**Left join** of `a` with lookup table `b`, on `left_on = [l1, ..., ln]` and
`right_on = [r1, ..., rn]`. Covered only when all of these hold; otherwise the
step is uncovered:

1. `right_on`, read as a list shape, is exactly `b`'s key shape. (The lookup
   must use `b`'s whole key, or it is not a function.)
2. Every column in `left_on` is in `a`'s key shape. (A limit of the core's
   current `key : K → A`, not of the idea.)
3. No value column of `b` has the name of a column of `a`.

Then `key` is `fun k => (p(l1), ..., p(ln))`, with `p` the projection in `a`.
The result's key shape is `a`'s. Its value shape is the pair (`a`'s value
shape, `b`'s value shape). The columns in `right_on` are not in the result.
Whether `li` and `ri` range over the same set is not checked here: Lean checks
it, and a mismatch (for example two releases) fails there. (Spec P1.)

**Group by and sum**, `by = [c1, ..., cm]`, summing column `x` into output
column `o`. Covered only when `x` is in the value shape; `by` columns may be in
either shape.

Then `key` is `fun k v => (p(c1), ..., p(cm))` and `val` is `fun v => p(x)`.
The result's key shape is the list `[c1, ..., cm]`, in the order written in the
notebook. Its value shape is `o`. All other columns are gone.

**The mean** is the same with `groupMean`.

**Written form.** A tuple of one part is written without parentheses. The
functions are always written as `fun` expressions with projections.

**Tested (scratch, Dec 19).** Applied to A1 the rules give `fun k => k.2`,
`fun k v => (k.1, v.2)` and `fun v => v.1`, which is what the golden Lean file
holds. A made-up case with three key columns, two left value
columns and a two-column join gives functions that Lean accepts.

**Shapes are recomputed, not recorded** (Dec 21, with the frame steps). The
rules above live in one module, `epiform.kinds.frame.shapes`, used by the
wrapper at call time and by the generator from the record.

**A step outside the rules is refused at call time** (Jane, Dec 21, for the
demo). The wrapper raises `ef.UncoveredOperationError` and records nothing.
That covers a join that is not a left join or breaks the three conditions,
an aggregation that is not the sum or mean of one value column, more than
one aggregation, and any `with_columns` other than `log1p` of one value
column written back to that column. A method the frame does not have is an
ordinary `AttributeError`. The fallback of spec P10 (wrap the result and mark
it uncovered) is not built.

**Operations on ID columns** (Jane, Dec 21, for the demo). A column is an ID
column when its role draws from an ID system in core. In `with_columns`, an
expression that reads an ID column and is more than a bare column reference
raises `ef.UndeclaredIdOperationError`. This also refuses the aggregations
and predicates that spec P9 allows, when written there.

**Join checks** (Jane, Dec 21, for the demo). `right-key-unique-and-non-null`
(P2; count: distinct keys with more than one row, plus rows with a missing
key) and `left-keys-found-in-right` (P3; count: distinct left keys with no
row on the right) are recorded on the join, pass or fail. Neither stops the
run.

**Open.** Aggregations with more than one output column. Inner joins on
value columns.

## 5. Meanings

A `DfMeaning` (Decided) has a `kind`, a `release`, `roles` (role name to column
name) and optionally `complete`.

| `kind` | Roles | Lean | Source | Status |
| --- | --- | --- | --- | --- |
| `TxQuant` | `sample`, `transcript`, `value` | `TxQuant W`, with `W : RnaMolecules Sample (G.TxId r)` | user, at `load_parquet` | Decided |
| `GeneQuant` | `sample`, `gene`, `value` | goal `W.geneTPM (G.geneOf r)` | user, by `claim` | Decided |
| `Log1pGeneQuant` | `sample`, `gene`, `value` | goal `fun p => Real.log (1 + (W.geneTPM (G.geneOf r) p : ℝ))` | user, by `claim` | Proposed Dec 26; the goal of all four demo cases |
| `GencodeTranscriptToGene` | `transcript`, `gene` | type of `gtf.transcripts` | knowledge base, at `load_gtf` | Golden (the kind's name is Proposed) |

The release `r` becomes the number in `G.TxId r`, `G.Gtf r` and `G.geneOf r`.
Two tables of different releases therefore have different key types, and a
join between them does not type-check. (Decided; spec P1, M6.)

`complete: true` on `TxQuant` is what makes the table's domain "every (sample,
transcript) pair". Without it the sum is not certified. (Decided.) **Open:**
what Lean type an incomplete `TxQuant` gets (after the prototype: an
unspecified domain).

### Checks when a meaning is attached (Decided Dec 20; details accepted with pull request 10)

`DfMeaning` is a plain record and checks nothing. The loader checks. Each kind
has an internal entry that says, for each key role, which set the column draws
from and whether core enumerates that set:

| `kind` | Role | Set | Enumerated |
| --- | --- | --- | --- |
| `TxQuant` | `sample` | the study's samples: the values that appear | no |
| `TxQuant` | `transcript` | GENCODE transcript IDs of the declared release | yes, in core |

`run.load_parquet` runs these checks in this order and raises at the first
failure. Each one that passes is recorded as a `Check` on the load.

| Order | `check` | `property` | `params` | Error |
| --- | --- | --- | --- | --- |
| 1 | `ids-carry-version` | P8 | `column` | `ef.UnversionedIdError` |
| 2 | `ids-in-declared-set` | P3 | `column`, `set` | `ef.UnknownIdError` |
| 3 | `key-rows-unique` | P20 | `columns` | `ef.DuplicateKeyError` |
| 4 | `rows-complete` (only with `complete: true`) | P20 | `columns` | `ef.IncompleteTableError` |

Each error carries the column name or names and `count`, the number of
offending values (for `rows-complete`, the number of missing pairs).
Completeness means the distinct key pairs number (values that appear in the
unenumerated column) times (size of the enumerated set).

The set's elements are read from the trusted GTF, found in the study's data
folder and verified by checksum. Only a role whose set is enumerated causes
anything to be read. A `claim` checks nothing. (Proposed.)

An operation that rewrites an ID column without being a declared mapping
(spec P9; case I3) raises `ef.UndeclaredIdOperationError` when it is called.
(Decided Dec 20 for this one branch.)

### Trusted sources (Decided Dec 20; details accepted with pull request 10)

`epiform.kb.validate_gtf_source(path)` checks a GTF before it is added to
core, in this order: every transcript ID carries a version, has one gene, and
is on one row.
It raises `epiform.kb.SourceValidationError`, which names the failed property
and a count. Core records the file's checksum, the number of IDs and a
fingerprint of the ID set (`urn:epiform:core:<release>:idset:<slug>`).

## 6. The Lean files

**Decided** (spec P12, and Dec 18 for the layout). Two files per study:

* `Study_<id>.lean`, generated. It holds the assumptions as variables (one
  `variable` line each, an assumption after the ones it depends on; Jane,
  Dec 22), one definition per recorded table (named `t_<op>` in A1, with the table's IRI in
  its comment), and one goal per claim (`Goal_claim`). It holds no proofs. The
  same record gives the same bytes.
* `Study_<id>_Proof.lean`. It imports the generated file and proves the named
  goals. It may not restate a goal and adds no axioms. Its header says who
  wrote it. It is kept while it still compiles against the generated file.

Only tables that a claimed output depends on are generated. (Decided, Dec 10.)

**For the demo** (Claude's choices with the generator, Dec 22; not yet
confirmed by Jane). `<id>` is the study name with every character other than
a letter, digit or underscore replaced by an underscore. The generator
refuses (`GenerationError`, no file) a record with no claim or several, two
steps of one kind, a step with no Lean translation, and one assumption needed
with two different releases. Every Lean phrase that belongs to a kind, a file
or an assumption is read from core (section 8); the generator holds the
file's fixed frame and the translation of each operation (`leftJoin`,
`groupSum`, `groupMean`, with key and value functions from the shape rules of
section 5). A definition's hypotheses are the loaded tables it depends on,
left inputs first. A use of a definition passes the explicit assumption
variables it depends on, in declaration order, then its hypotheses.

**Open.** How definitions are named when one operation kind occurs twice
(A1 has one of each), and how goals are named with several claims.

## 7. The certificate

**Golden.** A JSON file; `certificate.json` is the reference. One entry per
claimed output:

| Field | Meaning |
| --- | --- |
| `table`, `claim` | IRIs in the run record. |
| `verdict` | `certified` in A1. |
| `meaning` | The claimed meaning. |
| `rows_covered` | `of`: the Lean expression for the output's domain. `lean`: that predicate as Lean prints it, with projections of explicit pairs reduced. (Decided: the Lean predicate only, for the demo. Jane, Dec 24: Lean prints it; it is part of what the Lean check reports.) |
| `proved` | Goal, proof, the labelled meaning theorems the proof uses (`meaning_theorems`, a list that may be empty), the axioms it depends on, `origins`, and the SHA-256 of both Lean files. |
| `origins` | In each `proved` entry and in `characterization`: where each name the entry cites is declared, as Lean reports it. One entry per name, in the order proof, goal, labelled theorems, axioms: `name`, `kind` (`theorem`, `axiom`, `definition`, `other`), `module` (the Lean module) and `from` (`proof-file`, `generated-file`, `epiform-library`, `mathlib`, `lean` for Lean's own library, `other`). A name Lean did not report is left out, never guessed. (Jane, Dec 31: "it would be useful to have the theorems origin as part of the certificate.") |
| `checked_at_run_time` | Each check with its statement, result and count. A check on a join carries `used_in_proof`; checks appear even when the proof does not use them. (Decided.) A check made when a meaning was attached carries `licenses`: the load guarantee in the generated file that is written only because the check passed. (Proposed Dec 20.) |
| `assumed` | Load guarantees with identification tier, the user-declared meaning of the values, and the standing measurement assumption. (Reviewed by the maintainer.) Release and completeness are no longer assumed: they are checked when the meaning is attached. (Dec 20.) |

**Where the proof facts come from** (Decided, Dec 19). After compiling, Lean
is asked what each theorem in the proof file states and uses. The verdict
comes from the shape of the statement (the generated goal: `certified`; a
`Characterizes`: `contingent`; a `Falsifies`: `falsified`). A condition is the
text Lean prints for it. `meaning_theorems` and `known_wrong_theorems` are the
library theorems carrying those labels that the proof uses, following helper
lemmas and stopping at a labelled theorem. Nothing is read from comments. The
lists explain a verdict; they do not justify it. Who wrote a proof is not on
the demo's certificates.

**How the verify step works** (Dec 24; the choices marked so are Claude's,
not yet confirmed by Jane). `check_lean` compiles the generated file, then
the proof file, in a scratch folder, then runs an inspection program
(`python/epiform/verify/Inspect.lean.template`) that prints, as JSON, each
theorem's shape, labelled theorems and axioms, the rows covered per goal, and
any axiom the proof file declares. A proof file is rejected when it does not
compile (restating a goal fails this way, since the name is taken), declares
an axiom, or has a theorem resting on `sorry`. *Choice:* other axioms are
listed on the certificate and do not reject the file. *Choice:* a rejected
proof file gives `undetermined`, with no entry explaining why.
`build_certificate` takes facts about proofs from that report, facts about
checks and files from the record, and guarantee wording from core. *Choice:*
the sentence for each run-time check is a template in
`python/epiform/verify/certificate.py`. A `failure` entry's `left` and
`right` are filled only when both join inputs are loaded tables whose key
column draws from an ID system, and `reason` is `release-mismatch` only when
their releases differ; otherwise it is `type-error`.

**Verdicts** (spec M9, as amended Dec 19): `certified`, `contingent`,
`falsified`, `undetermined`. A generated file that does not type-check gives
`failed`, which is not a verdict on a goal. The certificate's shape for
`contingent` (a `characterization` entry) is fixed by the A2 golden files, and
for `failed` (a `failure` entry) by the A3 golden files. (Golden.) No golden
file shows `falsified` or `undetermined` yet. (Open.)

## 8. Core's entries (Decided Dec 20)

Core release `v1` is one named graph, `urn:epiform:core:v1`. (Decided Dec 7:
one named graph per core release.) It is written by a seed script
(`python -m epiform.kb.seed_v1 <data folder>`) to one file of sorted N-Quads,
`python/epiform/kb/releases/v1.nq`, which ships with the library. (Decided,
Jane, Dec 20, confirming Dec 10.) A test regenerates the file from the real
inputs and compares it with the committed one.

The library reads the release once, at the start of a run, into typed values
(`epiform.kb.core.read_core`), and stops there if an entry lacks a statement.
Loaders, generator and certificate use those values; a kind's roles are read
from core, not kept in the library. (Decided, Jane, Dec 20.)

**The IDs of an ID set are not in the graph.** Core holds a recipe (which
trusted file, which rows, which attribute), the number of IDs and a
fingerprint. The IDs are read from the checksum-verified file when a check
needs them. Jane (Dec 20): "not all users will need all of those ids
enumerated in the graph. Keeping a recipe for how to get those ids keeps the
core KG more manageable."

No blank nodes: a dataset's file is `<dataset>:file`, its checksum
`<dataset>:file:sha256`, and a kind's role `<kind>:role:<name>`.

**Terms.** Data-related statements use outside vocabularies where one fits:
DCAT 3 for datasets, versions, files and checksums, and PROV-O as in run
records. Transcripts, expression and meanings use Epiform's own terms
(`urn:epiform:vocab:`), since no outside vocabulary reviewed covers them
(`docs/prior-art/vocabularies.md`; Jane, Dec 20). An own term may point to an
outside term for readers, for example to `SO:0000673` for "transcript".

The tables below list the statements of each entry as property and value.
Properties without a prefix are Epiform's own.

### A trusted dataset: the GENCODE 38 annotation GTF

Subject: `urn:epiform:core:v1:dataset:gencode-38-annotation-gtf` (the IRI a
run record's `identifiedAs` already points to).

| Property | Value | Used by |
| --- | --- | --- |
| `rdf:type` | `dcat:Dataset` | |
| `dcterms:title` | "GENCODE human annotation, release 38 (GTF)" | certificate |
| `dcat:version` | "38" | |
| `release` | 38 | loader: the `r` in `G.Gtf r` |
| `dcat:distribution` | a `dcat:Distribution` with the file name, `dcat:byteSize`, `dcat:downloadURL` and an `spdx:checksum` (SHA-256) | loader: identification by exact checksum; download |
| `validated` | `ids-carry-version`, `one-gene-per-transcript`, `unique-transcript-ids` | the record that onboarding checked them |
| `loadGuarantee` | "one transcript row for every release 38 transcript, each with its gene" | certificate (`assumed`) |
| `leanType` | `G.Gtf 38` | generator |
| `shortName` | "GENCODE 38 annotation GTF" | generator: the definition's comment |
| `fullName` | "GENCODE release 38 annotation GTF" | certificate (`assumed`) |
| `leanAssumes` | the assumption `gencode` (below) | generator |

A second subject per covered way of loading it:

| Property | Value | Used by |
| --- | --- | --- |
| `rdf:type` | `LoadedTable` | |
| `ofDataset` | the dataset above | |
| `loader`, `loaderParams` | `load_gtf`, `{"features":["transcript"],"keep_cols":["transcript_id","gene_id"]}` | loader: is this combination covered? |
| `meaningKind`, `roles`, `complete` | `GencodeTranscriptToGene`, `{"transcript":"transcript_id","gene":"gene_id"}`, true | loader: the meaning of the loaded table |
| `leanTerm` | `gtf.transcripts` | generator |
| `leanBinder` | `gtf` | generator: the name of the hypothesis that stands for the file |

### An ID set: GENCODE 38 transcript IDs

Subject: `urn:epiform:core:v1:idset:gencode-38-transcript-ids`.

| Property | Value | Used by |
| --- | --- | --- |
| `rdf:type` | `IdSet` | |
| `ofSystem` | `urn:epiform:core:v1:idsystem:gencode-transcript`, which `identifies` our term `Transcript` (see also `SO:0000673`) | loader: a kind's role names the system, the declared release picks the set |
| `release` | 38 | |
| `takenFrom`, `takenFromFeature`, `takenFromColumn` | the dataset above; its `transcript` rows; attribute `transcript_id` | loader: where to read the elements |
| `size` | 237012 | loader: completeness check |
| `fingerprint` | SHA-256 of the sorted IDs joined by newlines | loader: the elements read are the ones onboarding saw |
| `leanType` | `G.TxId 38` | generator |

The ID system's own entry (`urn:epiform:core:v1:idsystem:gencode-transcript`, type `IdSystem`) has a `title`, the term it `identifies`, `idsCarryVersion` (`true` here), `leanType` (`G.TxId {release}`, for a certificate's failure entry) and `memberName` ("GENCODE release {release} transcript ID", for check sentences; both added Dec 24). The loader makes the `ids-carry-version` check only for columns whose system says so. *(Proposed Dec 21 with the loaders; `idsCarryVersion` is new.)*

### A meaning kind: `TxQuant`

Subject: `urn:epiform:core:v1:kind:TxQuant`.

| Property | Value | Used by |
| --- | --- | --- |
| `rdf:type` | `MeaningKind` | |
| `keyRole` | role `sample`, position 0, no `drawsFrom`: the study's own set, not enumerated | loader: no membership check |
| `keyRole` | role `transcript`, position 1, `drawsFrom` the ID system `gencode-transcript` | loader: checks at load; generator: key type |
| `valueRole` | `value` | shape rules |
| `leanName` | `TxQuant W` | generator; `{release}` in a `leanName` is filled from the meaning |
| `leanBinder` | `quant` | generator: the hypothesis name when a table is loaded with this kind. Kinds without one cannot be loaded by declaration. |
| `leanAssumes` | the assumption `rna-molecules` | generator |
| `guarantee` | "column {value} is the TPM of transcript {transcript} in sample {sample}" | certificate (`assumed`) |
| `holds` | "transcript-level TPM" | certificate (`assumed`): what a file with this meaning holds |

`GeneQuant` and `GencodeTranscriptToGene` have entries of the same shape.
`GeneQuant`'s Lean side is the goal `W.geneTPM (G.geneOf {release})`.

### Assumptions (Jane, Dec 22: these are core entries)

What a generated file assumes without proof is an entry of type
`LeanAssumption`, subject `urn:epiform:core:v1:assumption:<slug>`.

| Slug | `leanVariable` | `leanBinder` | `dependsOn` | `leanModule` |
| --- | --- | --- | --- | --- |
| `gencode` | `G` | `(G : Gencode)` | | `Epiform.Source.Gencode.Gtf` |
| `samples` | `Sample` | `{Sample : Type}` | | |
| `rna-molecules` | `W` | `(W : RnaMolecules Sample (G.TxId {release}))` | `gencode`, `samples` | `Epiform.Domain.Rna.Tpm` |

Each may carry `words`, the sentence the generated file prints for it. The
generated file imports the modules of the assumptions it uses.

**Sharing rule, for the demo only.** The same entry with the same release is
the same variable: every table in a file shares one `G`, one `Sample`, one
`W`. That is right only while a study has one set of samples. One entry
needed with two releases is refused. Deciding when two tables share a sample
set is the open problem behind this (see `docs/decisions.md`, Dec 22).

**Open.** How a release is linked to the dataset series it belongs to. How
GENCODE 19 has a dataset entry and no ID set entry: nothing in
the demo checks membership in release 19. The two SPDX checksum property
names (`spdx:algorithm`, `spdx:checksumValue`) are written from memory and
not yet checked against the DCAT text.

## 9. The study directory and the command (Proposed Dec 25; Claude's choices)

Jane (Dec 25): the stages can be run one at a time. Jane (Dec 26): for the
demo, also one command per example that chains the script run and the
stages and prints the report (`epiform run`).
A study is a directory; commands run inside it (Decided, Dec 10).

| Stage | Command | Reads | Writes |
| --- | --- | --- | --- |
| fetch | `epiform fetch` | core's trusted files | `data/<file>`, kept only with the published checksum |
| run | `python scripts/<script>.py` | `data/` | `runs/<run>/record.jsonld`, `runs/<run>/script.py` (a copy) |
| integrate | `epiform integrate <run>` | the record | `.epiform/store` |
| generate | `epiform generate <run>` | the record | `runs/<run>/Study_<id>.lean` |
| verify | `epiform verify <run> [--proof <file>]` | the generated file; the proof file given with `--proof`, if any (none is looked for) | `runs/<run>/certificate.json`, `runs/<run>/lean_output.txt`, `runs/<run>/Study_<id>_Proof.lean` (a copy of the proof checked) |
| show | `epiform show <run>` | `runs/<run>/certificate.json` | nothing; prints the report |
| all of run to verify | `epiform run <script>` | the script, `data/` | everything the run, integrate, generate and verify stages write |

* **One folder per run** (Jane, Dec 30). Everything a run produces is in
  `runs/<run>/`, so two runs of one study do not collide. Files written by a
  person or a model have homes outside the run folders: scripts in
  `scripts/`, proof files wherever the user keeps them (the demo: `proofs/<run>.lean`).
  A stage that uses such a file keeps a copy in the run folder: the run
  itself keeps `script.py` (the text of the file that called `ef.start`, read
  at that moment; nothing is kept when the call comes from a notebook cell or
  a prompt), and `verify` keeps the proof it checked as
  `Study_<id>_Proof.lean`. The copy shows the latest verification: a `verify`
  with no proof removes an earlier copy. No command writes or changes a
  proof file in its home.
* `verify` checks against the nearest `lean/` package above the study
  directory, or `--lean-dir`. It exits 0 whatever the verdict and prints it.
* `verify` and `show` print a report of the certificate (Jane, Dec 26:
  readable console output "similar to what you would see from something like
  pytest", passing checks green and failed red, hashes shortened). The report
  is computed from the certificate alone and adds nothing to it. Colour is
  used only when writing to a terminal, and never with `--no-color` or
  `NO_COLOR` set. Its last line states the verdict.
* `epiform run <script>` runs the script as its own Python process in the
  study directory, takes the run's name from the one new finished record in
  `runs/`, then does integrate, generate and verify for it. It stops at
  the first stage that cannot run. Before each of its four steps it prints
  a line saying what it is doing (`[2/4] integrate: ...`), with a blank line
  between steps; the report comes last. It does not fetch data and does not
  delete an earlier record: a run name can still be used once.
* The proof file is made visible (Jane, Dec 26: the demo must not give the
  impression that "the proof was generated just now"). `verify` takes
  `--proof <file>`, prints which proof file it checked and that it was
  written beforehand, and prints `proof file: none` when there is none.
  `generate` says that the file it wrote holds no proofs and that no command
  writes one.
* The output guides the order of work (Jane, Dec 26). `run.finish()` prints
  `wrote runs/<run>/record.jsonld` and names the next command, `epiform generate
  <run>`. `verify` checks a proof file only when `--proof` names it; it does
  not look for one (Jane, Dec 26: every case should show the same two calls,
  first without a proof and then with one). `generate` tells the user to run `verify`
  before writing a proof file, since a generated file that Lean rejects
  cannot be helped by a proof. When the verdict is `undetermined`, `verify`
  ends by saying that a proof file has to be written to settle the claim.
* A command exits 1 with a one-line reason when its input is missing.
* `verify` writes no certificate when Lean could not run the check at all
  (Lean missing, or the Lean package not built so the generated file's
  imports fail). It exits 1 and says so. A certificate is only ever about a
  check Lean actually made. (Dec 25, after the first run on the maintainer's
  machine.)
* `integrate` is not required by the later stages (the store is not read).

**Open.** A single command for all stages. What `generate` does with a proof
file that no longer matches. Whether `verify` should refuse a record that was
not integrated.

## 10. The dashboard's server (Proposed Dec 30; Claude's choices)

`epiform dashboard [--port 8765] [--assets <folder>]` serves one study
directory on `127.0.0.1`, read-only (`GET` only). Spec:
`docs/specs/2026-12-29-run-dashboard.md`.

| Address | Answer |
| --- | --- |
| `/api/study` | JSON: `{"study_dir", "runs": [{"name", "verdict", "files": [...]}]}` |
| `/api/runs/<run>/files/<key>` | the file's text as it is on disk; 404 when it is not there |
| `/api/runs/<run>/operations` | JSON: the run's operations and claim, each with its places, checks and meaning (below); 404 for an unknown run |
| `/api/runs/<run>/graph` | JSON: the run's record, and the core release it names, as nodes and links (below); 404 for an unknown run |
| anything else | the built page (`python/epiform/dashboard/static/`, not in git) |

* A run is a folder under `runs/` with a finished record. `verdict` is read from the
  certificate's first output, or is `null` when there is no certificate.
* `files` has six entries in stage order, with keys `script`, `record`,
  `generated`, `proof`, `lean_output`, `certificate`. Each has `title`,
  `written_by`, `path` (from the study directory, or `null`), `exists` and
  `note`. `path` is `null` when the file is not there.
* The run folder is the source of truth. The server reads every file from
  `runs/<run>/` and nowhere else, so the script and the proof it shows are
  the copies kept when the run started and when it was last verified.

### Two files beside the record, for view 1 (Proposed Dec 30; Claude's choices)

Both are additions. Neither is read by `generate`, neither takes part in any
node ID, and neither changes a generated file or a certificate (dashboard
spec, D-P3).

**`runs/<run>/positions.json`**, written by `run.finish()` with the copy of
the script:

```json
{"script": "script.py",
 "places": {"urn:epiform:op:4d63…": [{"line": 26, "column": 4, "end_line": 26, "end_column": 73}]}}
```

* One key per operation and claim, by node IRI. The value is a list, so an
  operation reached from two places in a script has two entries.
* Lines count from 1 and columns from 0, in characters, in the kept
  `script.py`. A place is the stretch Python reports for the call, so each
  call of a chain has its own. `group_by(...).agg(...)` is one operation:
  its place runs from `group_by` to the end of `agg(...)`.
* Only calls written in the script file itself are kept. A run started from
  a notebook cell or a prompt has no script copy and no positions file.

**`runs/<run>/meanings.json`**, written by `epiform verify` with the
certificate:

```json
{"meanings_version": "0", "run": "urn:epiform:run:…",
 "tidied_by": ["…"], "failed_definition": null, "failed_table": null,
 "tables": [{"table": "urn:epiform:table:4d63…", "definition": "t_join",
             "keys": "Sample × G.TxId 38", "values": "ℚ × G.GeneId 38",
             "rows": "fun x => True",
             "meaning": "fun k => (W.txTPM k, G.geneOf 38 k.2)",
             "as_derived": {"keys": "…", "values": "…", "rows": "…", "meaning": "…"}}],
 "claims": [{"claim": "urn:epiform:claim:…", "goal": "Goal_claim",
             "claimed": "fun p => Real.log (1 + ↑(W.geneTPM (G.geneOf 38) p))",
             "as_written": "…", "structure": {"kind": "fun", "…": "…"}}],
 "conditions": [{"theorem": "Epiform.Study.…", "lean": "fun p => …",
                 "structure": {"kind": "fun", "…": "…"}}]}
```

* The four parts are the four arguments of the table's Lean type
  (`Table K V dom den`), printed by Lean. Nothing is read from comments;
  the table IRI comes from the same outline the generator uses.
* **Tidying is done by Lean, with steps Lean checks, and is listed in
  `tidied_by`:** projections of explicit pairs are reduced (true by
  definition), then two theorems are used as rewrites and no others,
  `true_and` and `Set.mem_ofPred_eq`. `as_derived` holds the untidied text.
  The certificate's `rows_covered` is unchanged and still untidied.
* **Structure, for the words.** Each table also has `structure`, with
  one tree for each of `keys`, `values`, `rows` and `meaning`; each claim
  has one tree; and `conditions` holds, for each proved statement with a
  condition, the theorem's name, the condition as the certificate prints it
  and its tree. A tree is Lean's own reading of the tidied formula, written
  by the inspection program from the term, not parsed from text. Every node
  has `kind` and `lean` (that part's Lean text). The kinds are `fun`, `sum`,
  `count` and `exists` (each with `var`, `id`, `type` and a body; `id` tells
  two variables with one name apart), `var`, `part` (a half of a pair),
  `pair`, `pair_type`, `divide`, `add`, `equal`, `not_equal`, `at_most`,
  `or`, `and`, `log`, `number`, `true`, `same_number` (a conversion between
  number types, which the words leave out), `named` and `lean`. A `named`
  node is a definition carrying `@[words "phrase" "pattern"]`
  (`Core/Tags.lean`): it holds the definition's `name`, its `phrase` with
  slots in braces, the `slots` pattern (one entry per explicit argument: a
  slot name, `_`, or `(a, b)` for a pair) and the explicit `args`. Anything
  with no case is a `lean` node, and the page shows its Lean text as it is.
  The page draws words from these trees by fixed rules and writes no
  sentence of its own about a formula (D-P4).
* When Lean rejects a definition, `failed_definition` and `failed_table`
  name it, `tables` holds the definitions before it (Lean is asked about
  that part of the file alone), and `claims` is empty.

**`/api/runs/<run>/graph`** reads two files as graphs and works nothing out about the run:

```json
{"run": "a1-good",
 "record": {"nodes": [{"id": "urn:epiform:op:…", "kind": "Operation", "label": "join",
                       "details": [["op", "join"], ["params", "{…}"]]}],
            "links": [{"source": "urn:epiform:table:…", "target": "urn:epiform:op:…", "label": "generatedBy"}],
            "to_core": [{"source": "urn:epiform:file:sha256:…",
                         "target": "urn:epiform:core:v1:dataset:gencode-38-annotation-gtf", "label": "identifiedAs"}]},
 "core": {"release": "urn:epiform:core:v1", "nodes": [], "links": []},
 "by_name": [{"source": "urn:epiform:meaning:…", "target": "urn:epiform:core:v1:kind:TxQuant", "label": "kind, by name"}]}
```

An entry of a file is a node. A statement whose value is another entry's identifier is a link, named as the file names it; every other statement is a line of `details`. `label` is a short name for the picture only. `to_core` holds the record's statements that name a core entry; one found inside a nested value is named by its path (`params.set`). `core` is the release the record's run entry names, read from the library (the one file read from outside the run folder), or `null` when the library ships no such release. A core entry with no type statement has `kind` `"no type stated"`. `by_name` is the one list no file writes as links: a record meaning gives its kind as a name, and the server pairs it with the core `MeaningKind` whose `kindName` is that name, the lookup the library itself does.

**`/api/runs/<run>/operations`** puts side by side what the record, the
positions file, the meanings file and the certificate say about each operation, matched by
IRI: `operations` (each with `id`, `op`, `params`, `table`, `inputs`,
`file`: for a load, the identifier of the file it read, `places`, `checks`, `check_ids`: the identifiers of those checks in the same order, `meaning`, `failed`), `claim` (`id`, `table`, `places`,
`declared`, `claimed`, `as_written`, `structure`, `condition`: a contingent
run's condition as the certificate holds it, and `condition_structure`: the
tree the meanings file holds for the theorem the certificate names), `has_positions`, `has_meanings`,
`failed_definition`. A missing file leaves its part empty; nothing is
worked out in its place.
