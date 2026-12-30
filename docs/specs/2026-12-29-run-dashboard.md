# Run dashboard
Status: draft

*Started December 29, 2026 from a brainstorm between Jane and Claude. This is a skeleton: it records what has been decided and lists what has not. Wording is Claude's except where quoted. Only Jane sets `Status: approved`, and nothing is built from a draft.*

*The contract for the prototype is still `2026-12-10-toy-prototype.md`. This spec adds to it and changes none of its requirements. Work on it happens on branches off `dev`; `main` stays as demonstrated.*

## Goal

A web page, served on the user's own machine, that shows how the pieces of one Epiform run fit together.

Jane: "I want something that quickly shows a birds eye view of how all of the pieces fit together for debugging purposes as well as for explaining to others what an epiform run actually does." And: "I want something that tells the story visually and clarifies the parts of the story that are difficult to see by inspecting the raw files one by one."

After seeing it, a viewer should be able to say "that they have a better understanding of what we mean by 'table meaning' and also how operations in python are translated to changes to that meaning in lean" (Jane).

**Who it is for, in order.** First, someone watching about ten seconds of it in a video (Jane: "ten seconds in a video matters more right now"), in the application video if it is ready or in later videos for the repository, blog posts and colleagues. Second, someone debugging a run. The debugging use is a guess: Jane has reviewed pull requests and has not yet had to debug a run.

## Done-condition

**Not yet stated by Jane.** The list below is Claude's proposal, drawn from the brainstorm, for her to edit. A yes/no answer must be possible for each line.

- [ ] One command starts the page for a study directory, from a clean checkout after the demo's four runs.
- [ ] For each of the four demo runs the page opens with the claim selected and shows the Python claim statement, the derived meaning and the claimed meaning, in words by default.
- [ ] Selecting any operation shows its Python fragment, the meaning before it and the meaning after it.
- [ ] For `a3-release-19` the page shows the join as the place of failure and says that no meaning was derived for the claim.
- [ ] Nothing the page shows is computed by the page from data files: every fact comes from a file a stage wrote. *(Proposed; see Properties.)*
- [ ] *(Which of the five views below must exist for "done", and which are later, is open.)*

## Non-goals

*Proposed by Claude; none confirmed.*

- Editing anything. The page reads a study directory and writes nothing to it.
- Running stages (`generate`, `verify`) from the page.
- Hosting, accounts, or use by several people at once.
- Showing data values. Lean never sees data, and the page shows what the record and Lean hold, which is not the tables' contents.
- Replacing the console report or the certificate.

## Key ideas and decisions

Decisions are Jane's unless marked. Dates are December 2026.

1. **The unit is the operation** (Dec 29). Jane: "the notion of an 'operation' might be the natural level of granularity across the various files: the operation nodes in the graph, the corresponding def statements in the generated lean, and the runtime checks associated to that operation in the certificate." The claim is the one selectable thing that is not an operation.

2. **Five views, all wanted** (Dec 29; "I like all 5 of your original suggestions"). One spine, the operations in order, with the other views attached to it:
   1. *Meaning per operation.* Under each operation, the meaning Lean derived for its result: keys, values, which rows exist, what a value means. Agreed to be the most useful and the least available: the derived types are written in no file today.
   2. *Source of trust.* Each fact marked as proved by Lean, checked on the data at run time, or assumed; each certificate line linked to where it comes from.
   3. *Comparing two runs.* Shared operations drawn once; the pipeline forks where the runs differ; each branch ends in its verdict.
   4. *What stands behind a theorem.* From the theorem named in the certificate down through the library's layers to Mathlib.
   5. *Stage rail.* Script, record, generated file, proof file, certificate, in order, with who writes each; each opens the raw file.

3. **Layout** (outline accepted Dec 29). Stage rail across the top. Below it the operations as a pipeline. Below that a panel for the selected thing with three columns, and tabs for the same thing in the other files (Lean definition, record node, checks on the data, entries assumed from core).
   - For an operation the columns are: Python fragment, meaning before, meaning after.
   - For a claim (Jane): "the python statement of the claim (ie gene.claim(...)), the derived meaning, the claimed meaning."
   - On opening, the claim is selected (Jane: "CLAIM selected by default (or the first claim if later examples have multiple)").
   - The graph shown by default is the operations only. Jane: "I would like to have the ability to view the full graph when desired, but I like your idea of just showing the operations by default."
   - A failed run: the rejected operation is marked, and for the claim there is "some text explaining that the run failed before deriving the meaning for the final claim" (Jane).

4. **Meanings in words** (Dec 29). A Lean formula alone does not serve the ten-second viewer. Jane: "A viewer who is not used to reading lean would have a hard time picking anything out of that."
   - A switch chooses words or formula, and it starts on words. Jane prefers a switch to hovering: "Hover can be a bit annoying for longer text that you want to read carefully."
   - The words carry a disclaimer, shown with them, that they are "for illustrative purposes only and are not guaranteed to capture the full picture of what the lean code actually represents" (Jane). Lean checks the formula; nothing checks the words.
   - *Claimed side:* one wording per kind, written with the kind's entry in core, with slots for its parameters. *(Claude's proposal; not objected to.)*
   - *Derived side:* short labels on the named pieces of a formula (for example `W.txTPM`), with the structure around them (sum over a set, division, count, logarithm) drawn as mathematics by one general renderer. *(Claude's proposal; not objected to. It depends on Lean's output being tidied into a regular form first.)*
   - **Where labels are written.** A label is a fact about a definition, not part of it, so the knowledge base is where consumers read it; it is written beside the Lean definition, where a Lean reader sees it, and harvested from there. Jane: "I think writing them next to the Lean code is the way to go." This follows the Dec 17 decision on outside terms (for people in comments, for machines in the graph) and keeps one written copy.

5. **Python source per operation** (Dec 29).
   - The record does not hold source positions today. The wrapper can note where it was called from when an operation is recorded.
   - Positions are kept in a file separate from the record the generator reads, and outside the node-ID hashes, so that reformatting a script does not change IDs. Jane: "The Lean generator doesn't need that information so a separate file should work fine."
   - The page shows the script "as it was at the time of the run ideally" (Jane). A copy is kept, tucked away: "not adding a new file to the study base directory for each run."
   - One operation reached from several places in a script: "Long term, I would like such a join node to point to both locations in python." A list of places from the start *(Claude: no harder than one)*.

6. **Branches** (Dec 29). Work goes to feature branches off `dev`; `main` is left as demonstrated.

## Properties

*None has been stated by Jane yet. Each line below is a question from Claude, not a property.*

- Should it hold that, for any run, everything the page shows can be traced to a named file written by a stage, so the page can never disagree with the certificate?
- Should it hold that, for any run, the verdict on the page is the certificate's verdict, read and not recomputed?
- Should it hold that adding source positions and meanings changes no node ID, no generated Lean file and no certificate of an existing run?
- Should it hold that, for any formula, the words shown were assembled only from labels written beside Lean definitions and the kind's wording in core, with nothing invented by the page?
- Should it hold that the page shows something sensible for a run at any stage: record only, generated but unverified, verified without a proof?

## Example cases

The first real problem is the four demo runs as they stand on `main`.

| # | Run | What the page must make visible |
|---|---|---|
| D1 | `a1-good` | Claim selected. Derived and claimed meaning read as the same thing. Verdict certified. |
| D2 | `a2-mean` | Derived meaning differs from the claimed one by a division by the number of transcripts. Verdict contingent, with the condition. |
| D3 | `a3-release-19` | The join is marked as the failure. Its two inputs show release 38 and release 19. The claim says no meaning was derived. |
| D4 | `a4-log1p` | The logarithm sits inside the sum in the derived meaning and outside it in the claimed one. Verdict contingent. |
| D5 | a script with the same join written twice | One operation, two source places. *(Not a demo script; needed only if the list of places is in scope.)* |

*What Lean prints today for D2, untidied (scratch run, Dec 29):* `t_join : Table (Sample × G.TxId 38) (ℚ × G.GeneId 38) (fun x => True) fun k => (W.txTPM k, G.geneOf 38 k.2)` reads well; the mean and logarithm steps print with leftover pairs and `True ∧`.

## Load-bearing parts

Where a mistake would make the page say something false. Read closely here.

- **Reading derived meanings out of Lean.** A new output of the verify stage (or a stage beside it). It must report what Lean derived and nothing else.
- **Tidying formulas.** Any simplification must not change the meaning. If tidying is done inside Lean it can be made safe by construction; if done on text, it cannot.
- **The renderer from formula to words.** The one place where the page could say more or less than the formula does.
- **Source positions.** They must stay out of node identity (prototype spec, P5: a refactored script records the same IDs).
- **Label tag in Lean.** Declaring a new tag is a change under `lean/Epiform/Core/`, which needs Jane's review.
- **Interface changes.** A new file for meanings, a new file for source positions and the kept copy of the script are additions to `docs/interfaces.md`.

## Open questions

1. The done-condition, and which of the five views it requires.
2. Which view is built first. The ten-second shot is the claim panel (view 1 with words).
3. Where derived meanings are written: a new file beside the certificate, or a section of the certificate.
4. Where the kept copy of the script and the source positions go, given "tucked away".
5. What the page is built with (Jane mentioned cytoscape.js or similar) and how it is started. A new dependency needs Jane's word.
6. How labels are harvested from Lean into core, and whether core's release file changes when a label does.
7. What the disclaimer says exactly, and whether it also appears in a video frame.
8. How view 4 gets its information: the certificate lists only labelled theorems today.
9. Whether `integrate` and the store have a part in this, since nothing reads the store yet.
10. Prior art. If this becomes multi-week work, a two-hour check comes before approval (viewers for provenance graphs, proof-state viewers, pipeline lineage tools).

## What I could not verify

- Whether tidied formulas are short enough to fit a panel. Only the untidied output of one run (`a2-mean`) has been seen.
- Whether a label attached to a Lean definition as a tag can hold free text and be read back as the existing marker tags are.
- What positions Python reports for chained calls split over several lines, and whether reading the calling frame behaves the same under `epiform run`.
- That shared operations have identical IDs across two runs, which view 3 relies on. It follows from how IDs are computed and was not compared directly.
- How much dependency information Lean can report cheaply for view 4.
- No estimate of effort has been made for the whole; pieces were estimated in conversation only (extraction one to two hours, tidying two to four, for Jane and Claude together).
