# Interface contracts

Status: draft for review (2026-12-18). Not yet approved by the maintainer.

This document fixes the shapes that pass between the parts of the prototype:

    notebook  →  wrappers  →  run record  →  generator  →  Lean files  →  certificate

It is written from the approved golden files in `examples/tx2gene/golden/a1/`
and from `docs/decisions.md`. Where this document and the golden files
disagree, the golden files win. Where this document and the spec disagree, the
spec wins.

Each item is marked:

* **Decided**: settled by the maintainer (see `docs/decisions.md`).
* **Golden**: not discussed on its own, but fixed by an approved golden file.
* **Proposed**: written here for the first time; awaiting review.
* **Open**: not settled. Do not build on a guess; ask.

## 1. Names (IRIs)

| Thing | IRI | Status |
| --- | --- | --- |
| Vocabulary term | `urn:epiform:vocab:<term>` | Decided |
| Core release | `urn:epiform:core:<release>` | Golden |
| Dataset known to core | `urn:epiform:core:<release>:dataset:<slug>` | Golden |
| Run (also the name of its graph) | `urn:epiform:run:<study>:<name>` | Decided |
| File | `urn:epiform:file:sha256:<sha256 of the bytes>` | Golden |
| Operation | `urn:epiform:op:<hash>` | Decided |
| Table | `urn:epiform:table:<hash of the operation that made it>` | Decided |
| Meaning | `urn:epiform:meaning:<hash>` | Golden |
| Run-time check | `urn:epiform:check:<hash>` | Golden |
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
uncovered call is recorded (spec P10). How a failure before `finish` is
recorded (cases A3, I4 to I6).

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
| `ef.load_gtf(f, features=["transcript"], keep_cols=["transcript_id", "gene_id"])` | `load_gtf` | `features`, `keep_cols` | `gtf.transcripts`, with `gtf : G.Gtf r` | Decided |
| `ef.load_parquet(f, meaning=DfMeaning(kind="TxQuant", ...))` | `load_parquet` | `{}` | a hypothesis `quant : TxQuant W` | Decided |
| `a.join(b, left_on=, right_on=, how="left")` | `join` | `how`, `left_on`, `right_on` | `a.leftJoin key b` | Decided |
| `a.join(..., how="inner")` | `join` | as above | `a.lookupJoin key b` | Proposed (no golden file) |
| `a.group_by(cols).agg(pl.col(c).sum())` | `group_by_agg` | `by`, `aggs: [{output, function: "sum", column}]` | `a.groupSum key val` | Decided |
| the same with `.mean()` | `group_by_agg` | `function: "mean"` | `a.groupMean key val` | Proposed (case A2, no golden file yet) |

Any other `load_gtf` arguments, any other meaning kind, and any other call
have no Lean translation in the prototype. (Decided: only the demo's
combinations.)

**Open: how `key` and `val` are derived.** In the golden Lean file the join's
key is `Prod.snd`, the grouping key is `fun k v => (k.1, v.2)` and the summed
value is `Prod.fst`. These pick columns out of a table's key and value tuples.
The golden files show the answer for A1 but there is no stated rule that takes
column names and roles to these functions. The generator needs that rule, and
it is the subtlest part of this document.

## 5. Meanings

A `DfMeaning` (Decided) has a `kind`, a `release`, `roles` (role name to column
name) and optionally `complete`.

| `kind` | Roles | Lean | Source | Status |
| --- | --- | --- | --- | --- |
| `TxQuant` | `sample`, `transcript`, `value` | `TxQuant W`, with `W : RnaMolecules Sample (G.TxId r)` | user, at `load_parquet` | Decided |
| `GeneQuant` | `sample`, `gene`, `value` | goal `W.geneTPM (G.geneOf r)` | user, by `claim` | Decided |
| `GencodeTranscriptToGene` | `transcript`, `gene` | type of `gtf.transcripts` | knowledge base, at `load_gtf` | Golden (the kind's name is Proposed) |

The release `r` becomes the number in `G.TxId r`, `G.Gtf r` and `G.geneOf r`.
Two tables of different releases therefore have different key types, and a
join between them does not type-check. (Decided; spec P1, M6.)

`complete: true` on `TxQuant` is what makes the table's domain "every (sample,
transcript) pair". Without it the sum is not certified. (Decided.) **Open:**
what Lean type an incomplete `TxQuant` gets.

## 6. The Lean files

**Decided** (spec P12, and Dec 18 for the layout). Two files per study:

* `Study_<id>.lean`, generated. It holds the assumptions as variables, one
  definition per recorded table (named `t_<op>` in A1, with the table's IRI in
  its comment), and one goal per claim (`Goal_claim`). It holds no proofs. The
  same record gives the same bytes.
* `Study_<id>_Proof.lean`. It imports the generated file and proves the named
  goals. It may not restate a goal and adds no axioms. Its header says who
  wrote it. It is kept while it still compiles against the generated file.

Only tables that a claimed output depends on are generated. (Decided, Dec 10.)

**Open.** How definitions are named when one operation kind occurs twice
(A1 has one of each). How `<id>` is formed from a study name with characters
Lean does not allow (A1 turns `tx2gene-demo` into `tx2gene_demo`). What the
generated file contains when a step has no Lean translation.

## 7. The certificate

**Golden.** A JSON file; `certificate.json` is the reference. One entry per
claimed output:

| Field | Meaning |
| --- | --- |
| `table`, `claim` | IRIs in the run record. |
| `verdict` | `certified` in A1. |
| `meaning` | The claimed meaning. |
| `rows_covered` | `of`: the Lean expression for the output's domain. `lean`: that predicate as Lean prints it. (Decided: the Lean predicate only, for the demo.) |
| `proved` | Goal, proof, closing theorem, who wrote the proof, the axioms it depends on, and the SHA-256 of both Lean files. |
| `checked_at_run_time` | Each check with its statement, result, count, and `used_in_proof`. Checks appear even when the proof does not use them. (Decided.) |
| `assumed` | Load guarantees with identification tier, user-declared meaning, release and completeness, and the standing measurement assumption. (Reviewed by the maintainer.) |

**Open.** The verdict vocabulary beyond `certified` and the certificate's
shape for a refutation (A2: which known-wrong theorem, and its condition) and
for a failure at the join (A3). These wait for the A2 and A3 golden files.

## 8. What is not in this document yet

* Golden files and shapes for A2 (the mean) and A3 (release mismatch).
* The rule for deriving `key` and `val` (section 4).
* The knowledge base's own graph: how core records a dataset, its checksum
  and its meaning.
* The study directory layout (staging folder, data folder, where the Lean
  files and the certificate are written).
* The command-line interface.
