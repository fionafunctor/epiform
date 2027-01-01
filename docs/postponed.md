# Postponed until after the demo

Real problems we met while building the prototype and chose not to solve yet,
usually because the tx2gene demo narrowly avoids them. Each entry says what
the problem is, how the demo gets around it, and what was said about solving
it. Dates point to `docs/decisions.md`, where the discussion is logged, or to
the spec (`docs/specs/2026-12-10-toy-prototype.md`).

This file is the home for such items from Dec 22 on (Jane). An entry leaves
this file when it is solved or dropped, with a line in the decision log.

"Idea" marks something discussed, not something decided, unless it says
decided.

## 1. Meanings and sets

**1.1 When do two tables share an assumption?** (Dec 22)
The generated Lean states `Sample` and `W` (the RNA molecules in the study's
samples) once, and every table shares them. Nothing says two tables with a
`sample` column really have the same samples. Wrongly sharing is the dangerous
direction: it lets Lean combine tables that are about different things.
*Demo:* the rule is "same core entry, same release, same variable", right
only while a study has one sample set.
*Ideas (Jane):* besides predefined finite sets, users create custom ones "for
things like samples in a given study", and "specify in python whether two
tables sample_id columns have the same underlying patient set or not".

**1.2 Sets that differ but overlap.** (Jane, Dec 22)
Two sample sets that are different and share some members. No idea discussed
yet beyond naming the problem.

**1.3 Sets as public building blocks for meanings.** (Jane, Dec 20)
Users can only pick a predefined meaning (`TxQuant`, `GeneQuant`).
*Idea (Jane):* a finite-set class with a predefined instance for each Lean
type in core that stands for a finite set; an instance knows its Lean type and
gets its elements from the knowledge graph; users "create new meanings on the
fly that could be part of the generated lean code instead of having to select
a predefined table meaning from the core". Sets that are not enumerated are
supported without the membership checks. `release=` in `DfMeaning` may then be
redundant.
*Demo:* the same information sits in an internal entry per kind.

**1.4 Meanings defined by users in Python, translated to Lean.** (Jane, Dec 18)
Related to 1.3. Not designed.

**1.5 Incomplete tables.** (Jane, Dec 20)
A table missing some (sample, transcript) pairs is a weaker statement, not an
error.
*Demo:* a failed completeness claim is an error at load; without the claim
the sum is not certified.
*Idea (Jane):* leave the domain as an unspecified predicate in the generated
Lean; the sum is then provable only for the (sample, gene) pairs whose
transcripts are all present. Open with it: what Lean type an incomplete
`TxQuant` gets.

**1.6 One assumption needed at two releases.** (Dec 22)
A quant table declared at release 19 with a claim at release 38 needs two
`W` variables. Jane: it "should produce a similar error to A3", that is, reach
Lean and fail there.
*Demo:* the generator refuses with an error and writes no file. Nothing about
it is hard except naming the two variables (see 4.1).

**1.7 Gene IDs have no ID system in core.** (Dec 21)
Only transcript IDs are ID columns, so the ID-column rules never apply to a
gene column.

**1.8 Name versus referent.** (Jane, Dec 12; parked Dec 17)
An ID with its release is treated as its own transcript. Several IDs for one
underlying thing, a canonical entity with aliases, and a taxonomy of
reference sequences (DNA, RNA, gene product) all wait for a second use.

**1.9 Products as indexed families.** (Jane, Dec 19)
Keys and values are nested pairs (`k.2`, `v.1`). Jane's long-term preference
is families of projections indexed by column name. The record speaks in
column names, so the change stays on the Lean side.

## 2. Operations the wrappers and Lean cover

**2.1 No fallback for uncovered calls.** (Dec 21)
Spec P10 says an uncovered call runs and its results are marked uncovered.
*Demo:* a step outside the rules raises an error, and a method the frame
lacks is an ordinary attribute error. This can refuse valid work and cannot
give a false certificate. How an uncovered call is recorded is undecided.

**2.2 Operations on ID columns.** (Dec 21; spec P9)
*Demo:* `with_columns` refuses any expression that reads an ID column and is
more than a bare column reference, which refuses cases P9 allows
(aggregations, predicates, orderings). Declared ID-to-ID mappings are not
built.
*Ideas (Dec 10, in the spec under "Future: verifying ID-to-ID mappings"):*
classify operations on ID columns; a join rule based on "equal values mean
the same entity"; per-ID content digests across releases; run-time checks on
declared mappings; a list of known-bad mappings.

**2.3 Joins.** (Dec 18 to 21)
Only a left join whose right side is keyed by the whole join key. Inner
joins, joins on value columns, and joins on part of the right key are
uncovered.

**2.4 Coverage of a join from run-time counts.** (Dec 18)
`leftJoin` is accepted in Lean only when coverage follows from the types. The
run-time count of keys found is recorded but does not reach Lean as a fact.

**2.5 A failed join check and the certificate.** (Dec 20 to 21)
A failed P2 or P3 check is recorded and the run continues. What the
certificate says when a check failed and Lean still proves the goal is not
settled in the verdict vocabulary (the spec says "uncertified", which is not
one of the verdict words).

**2.6 Aggregations.** (Dec 20)
One aggregation per `agg`, sum or mean only. Several output columns are
uncovered.

**2.7 Filters.** (Jane, Dec 13)
Decided in direction: a filter restricts the function to the part of the
domain where the condition holds. Not in the wrappers. Open: the Lean
bookkeeping (subtype or domain predicate); filters on estimated values
(`tpm > 1`), which need a separate notion of recorded values and bring
selection bias the framework does not capture.

**2.8 Loaders.** (Dec 18)
Only the demo's GTF combination (transcript rows; `transcript_id` and
`gene_id`) has a Lean meaning. Other combinations, other file types, and a
file whose checksum core does not know are errors.

**2.9 Literal lists in expressions.** (Dec 14 to 18)
Decided in principle: record the hash and size. No shape defined, since the
demo has none.

**2.10 Estimates.** (Dec 13)
The estimate flag and `log1p` as a primitive are nice-to-haves, not built.

**2.11 Merging records (P4).** (Dec 20)
No merge of ledgers and no Lean proof of the merge laws: one graph per run.

## 3. Runs, records and studies

**3.1 Run name versus attempt identity.** (Dec 21; agreed by Jane)
Every attempt under one name has the same run identifier and graph name.
*Demo:* unfinished records carry a start time in the file name and are never
loaded into the store.
*Idea (agreed):* each execution gets its own identifier and graph; the name
is a label attempts share; the study graph records which attempt is accepted.
Operation identifiers stay content-based, so counting the attempt graphs a
step appears in gives what a multiple-testing check needs. Design it with the
study UUID. Not worked out: how certificates and Lean file names refer to an
attempt.

**3.2 Study UUID and display name.** (Jane, Dec 18)
A study is identified by the string given to `ef.start`.

**3.3 Mining unfinished records for multiple testing.** (Jane, Dec 21)
Unfinished records are kept so that "tests performed in them still make it in
to the bias check". The check itself is not built.

**3.4 `study.toml`.** (Jane, Dec 18)
Dropped from the prototype; returns with rules whose timing matters.
Supporting both routes is the long-term aim.

**3.5 The graph store.** (Dec 22 to 24)
*Demo:* `integrate` loads a finished record into a local store and marks it
accepted. Nothing reads the store afterwards: the generator and the
certificate work from the record file. Not built: generating Lean from the
store (the plan's "study graph to Lean"); accepting as a decision separate
from loading; un-accepting a run; the per-machine graph of local paths;
re-checking studies when core changes; study-to-study imports and graduation
into core (Dec 7). The store is rebuilt from files, so it is not yet a source
of truth for anything.

**3.6 Several runs in one study.** (Dec 19)
Every run generates `Study_<id>.lean`, so two runs of one study collide.

**3.7 Data folder shared across studies.** (Jane, Dec 18)
Each study has its own; sharing downloads (dvc or similar) is for later.

**3.8 Unknown Polars version.** (Jane, Dec 18)
Decided: a run on an untested version is uncertified. Not built: the version
check, and a user override that adds an assumption to the certificate.

## 4. Generated Lean and proofs

**4.1 Names of definitions, goals and variables.** (Dec 22)
Definitions are named by operation kind (`t_join`), goals `Goal_claim`,
assumptions by one fixed variable each.
*Demo:* the generator refuses two steps of one kind, several claims, and one
assumption at two releases. Jane: "we need a more robust naming schema".
*What a scheme must satisfy (Claude's list, not yet discussed):* the same
record gives the same names; a name should survive an unrelated edit to the
notebook, because saved proof files refer to names and are reused while they
compile; names should be readable; certificates name definitions too. Naming
by position reads well and shifts on edits; naming by identifier is stable
and unreadable.

**4.2 What the certificate shows when generation is refused.** (Dec 22)
A refusal gives no Lean file. Unsettled, and it meets 1.6.

**4.3 Who writes the proofs.** (Jane, Dec 13)
The demo's proof files are saved, written once. The LLM call when a proof
stops compiling, the LLM choosing the known-wrong theorem live, and custom
tactics to reduce reliance on LLMs are later. Proof authorship is left out of
the certificate (knowledge graph later; Dec 19).

**4.4 Words on the certificate.** (Jane, Dec 18 to 19)
The rows covered and the condition under which the mean is right appear as
Lean prints them. English templates, stored with the theorem in the knowledge
base, come later.

**4.7 The certificate's own gaps.** (Dec 24)
*Demo:* one output per certificate (one claim). A rejected proof file gives
`undetermined` with no reason recorded. A `failure` entry explains a join
between two loaded tables only; a type error anywhere else is reported as
`type-error` with the definition's name. The sentences for run-time checks
are templates in Python, written for the six checks the demo has ("pair" is
fixed in two of them). Axioms beyond Lean's standard three are listed, not
judged. Lean's raw output is named (`lean_output.txt`) but saving it beside
the certificate is left to a command that does not exist yet.

**4.8 The command is one stage at a time.** (Jane, Dec 25)
`epiform fetch | integrate | generate | verify` each do one stage; the
script is run with plain Python. `epiform run <script>` (Jane, Dec 26)
chains the script and the three stages for the demo, but it is a plain
chain: it does not fetch, and it cannot take a study with several scripts
from start to finish. A run name can be used once, so running a script
again means deleting its record by hand. Nothing calls an LLM when a proof file is
missing or stale: the demo's proof files are committed.

**4.5 Conditional certificates (M10).** (Jane, Dec 13)
"Wrong in general, harmless here", and what happens to such results when a
rerun fails the condition. Long-term.

**4.6 More verdicts shown.** No golden file shows `falsified` or
`undetermined`.

## 5. Core and trusted sources

**5.1 How a release is linked to its dataset series.** Open in
`docs/interfaces.md`, section 8.

**5.2 GENCODE 19 has no ID set entry.** Nothing in the demo checks
membership in release 19.

**5.3 File identification.** (Dec 10 to 13)
Exact checksum only. Other tiers, and whether to use tximeta or seqcol
digests, are for later (Jane: "Let's revisit this later").

**5.4 How core is edited.** (Dec 10)
Decided shape: utilities that emit reviewable changesets. The demo has only a
seed script.

**5.5 SPDX property names** in core are written from memory and unchecked.

## 6. Out of the prototype altogether

**6.1 Leakage.** (Jane, Dec 12) The whole leakage demo, with properties P13
to P19 and cases L1 to L10, kept in the spec under "Deferred". Jane wants to
return to it through meanings.

**6.2** Multiple-testing checks, temporal leakage, model fitting, metrics and
splits; pandas, R, SQL, lazy frames; tools that are not table operations
(Salmon and the like); sensitive data; a UI. See the spec's non-goals.

## 7. Run dashboard

**7.1 View 4, what stands behind a theorem.** (Jane, Dec 31: "wait on View 4
until after Jan 7.") From a theorem the certificate names, down through the
library's layers to Mathlib. `epiform verify` already walks a proof's
dependencies to find labelled theorems, and Lean reports each name's module,
kind and lines; how large that graph is has not been measured.

**7.2 More about each theorem on the certificate.** (Dec 31) The certificate
names where a theorem is declared. Showing its statement, or opening a file
at its lines, was left out of the short version of view 2. A library
theorem's text is outside the run folder, so `verify` would have to copy it.

**7.3 Marking the lines that differ** when two runs' files are shown side by
side. (Jane, Dec 31: left out "for now".)

**7.4 Whether a record's meaning should name its core kind by identifier.**
(Jane, Dec 31: "we should revisit the question of whether to make these
links an official part of the record format.") Today a record's meaning gives
its kind as a name (`"kind": "TxQuant"`) and the library finds the core entry
by that name. The graph page draws the pairing, found the same way and marked
as found by name, not as a link a file writes. Writing the core kind's
identifier into the record would make it a stated link. It would change the
record format, the golden records and the interface document, and possibly
the identifiers of meanings, which has not been checked.

## What this list may be missing

It was assembled on Dec 22 from the decision log, the spec, the interface
document and thread notes. Items discussed only in conversation before Dec 14
and never logged may be absent. Entries 4.1 (the list of requirements) and
2.5 are Claude's wording and have not been reviewed.
