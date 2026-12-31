# Run dashboard
Status: approved (2026-12-30, by Jane)

*Started December 29, 2026 from a brainstorm between Jane and Claude. Wording is Claude's except where quoted. Approved by Jane on December 30 together with the libraries under "Building blocks" (her choice on a decision card: "Approve spec and libraries"). Parts still marked open are settled as each view is built.*

*The contract for the prototype is still `2026-12-10-toy-prototype.md`. This spec adds to it and changes none of its requirements. Work on it happens on branches off `dev`; `main` stays as demonstrated.*

## Goal

A web page, served on the user's own machine, that shows how the pieces of one Epiform run fit together.

Jane: "I want something that quickly shows a birds eye view of how all of the pieces fit together for debugging purposes as well as for explaining to others what an epiform run actually does." And: "I want something that tells the story visually and clarifies the parts of the story that are difficult to see by inspecting the raw files one by one."

After seeing it, a viewer should be able to say "that they have a better understanding of what we mean by 'table meaning' and also how operations in python are translated to changes to that meaning in lean" (Jane).

**Who it is for, in order.** First, someone watching about ten seconds of it in a video (Jane: "ten seconds in a video matters more right now"), in the application video if it is ready or in later videos for the repository, blog posts and colleagues. Second, someone debugging a run. The debugging use is a guess: Jane has reviewed pull requests and has not yet had to debug a run.

## Done-condition

Jane, Dec 30: "The done condition is a working dashboard supporting at least views 1 and 5. View 3 is also targetted, but may be dropped if it proves to be too time consuming. 2 and 4 are nice-to-haves but not must haves." Build order: "5 -> 1 -> 3 -> 2 -> 4."

**Required**
- [ ] One command starts the page for a study directory, from a clean checkout after the demo's four runs.
- [ ] *View 5, stage rail.* The files of the selected run are shown in the order they are made, each with who writes it, and each opens the raw file.
- [ ] *View 1, meaning per operation.* Selecting an operation shows its Python fragment, the meaning before it and the meaning after it.
- [ ] The page opens with the claim selected and shows the Python claim statement, the derived meaning and the claimed meaning, in words by default, with a switch to the formula.
- [ ] For `a3-release-19` the page shows the join as the place of failure and says that no meaning was derived for the claim.
- [ ] The properties below hold.

**Targeted; may be dropped if it takes too long**
- [ ] *View 3, comparing two runs.*

**Nice-to-have**
- [ ] *View 2, source of trust.*
- [ ] *View 4, what stands behind a theorem.*

*The detailed lines under "Required" are Claude's reading of "supporting views 1 and 5"; Jane, Dec 30: "'Required' section looks good."*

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

3. **Layout** (outline accepted Dec 29). Stage rail across the top. Below it the operations as a pipeline. Below that a panel for the selected thing with three columns, and tabs for the same thing in the other files (Lean definition, record node, checks on the data, entries assumed from core). *Amended Dec 31 (Jane): the run buttons, the study directory, "Read again" and "Compare with" move to a side panel that folds away; the file boxes across the top are drawn compactly; graph views, when built, get a page of their own reached from the side panel, not a place in the operations row. Wording of this amendment is Claude's.* *Amended Dec 31 (Jane asked for the graph page; wording is Claude's): the graph page shows one run's record and the core release that record names, each as the entries and links its file holds, with the record's links into core drawn between them. The core release is read from the library, not from the run folder: this is the one exception to "the page reads only the run folder", made because a release is named by the record and never changes.*
   - For an operation the columns are: Python fragment, meaning before, meaning after.
   - For a claim (Jane): "the python statement of the claim (ie gene.claim(...)), the derived meaning, the claimed meaning."
   - On opening, the claim is selected (Jane: "CLAIM selected by default (or the first claim if later examples have multiple)").
   - The graph shown by default is the operations only. Jane: "I would like to have the ability to view the full graph when desired, but I like your idea of just showing the operations by default."
   - A failed run: the rejected operation is marked, and for the claim there is "some text explaining that the run failed before deriving the meaning for the final claim" (Jane).

4. **Meanings in words** (Dec 29). A Lean formula alone does not serve the ten-second viewer. Jane: "A viewer who is not used to reading lean would have a hard time picking anything out of that."
   - A switch chooses words or formula, and it starts on words. Jane prefers a switch to hovering: "Hover can be a bit annoying for longer text that you want to read carefully."
   - The words carry a disclaimer, shown with them (Jane, Dec 30): "Plain English translations are for illustrative purposes only. Lean code is the actual source of truth." Lean checks the formula; nothing checks the words.
   - *Claimed side:* worded by the same labels and drawing rules as the derived side (Jane, Dec 30).
   - *Derived side:* short labels on the named pieces of a formula (for example `W.txTPM`), with the structure around them (sum over a set, division, count, logarithm) drawn as mathematics by one general renderer. *(Claude's proposal; not objected to. It depends on Lean's output being tidied into a regular form first.)*
   - **Where labels are written.** A label is a fact about a definition, not part of it, so the knowledge base is where consumers read it; it is written beside the Lean definition, where a Lean reader sees it, and harvested from there. Jane: "I think writing them next to the Lean code is the way to go." This follows the Dec 17 decision on outside terms (for people in comments, for machines in the graph) and keeps one written copy.

5. **Python source per operation** (Dec 29).
   - The record does not hold source positions today. The wrapper can note where it was called from when an operation is recorded.
   - Positions are kept in a file separate from the record the generator reads, and outside the node-ID hashes, so that reformatting a script does not change IDs. Jane: "The Lean generator doesn't need that information so a separate file should work fine."
   - The page shows the script "as it was at the time of the run ideally" (Jane). A copy is kept, tucked away: "not adding a new file to the study base directory for each run."
   - One operation reached from several places in a script: "Long term, I would like such a join node to point to both locations in python." A list of places from the start *(Claude: no harder than one)*.

6. **Branches** (Dec 29). Work goes to feature branches off `dev`; `main` is left as demonstrated.

## Properties

Adopted by Jane on Dec 30 ("I agree with all of the properties you listed in the spec"). Wording by Claude.

- **D-P1 (ownership).** The page uses the run's files as they are. It does not compute or recompute anything that has a home in those files, and if a run has not gone through every stage it does not work out what is missing. It may compute what exists only to make the page understandable (layout, highlighting, the wording of a formula from its labels). Jane, Dec 30: "if it makes sense for the app to 'own' something, it can compute it. If it makes sense for something else (like a pipeline step) to own it, it should not be computed by the app."
- **D-P2 (verdict is read).** For any run, the verdict on the page is the certificate's verdict, read and not recomputed.
- **D-P3 (nothing existing changes).** Adding source positions and meanings changes no node ID, no generated Lean file and no certificate of an existing run.
- **D-P4 (words are assembled, not invented).** For any formula, the words shown are assembled only from labels written beside Lean definitions, by fixed drawing rules. The page adds none.
- **D-P5 (any stage).** The page shows something sensible for a run at any stage: record only, generated but not verified, verified without a proof.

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

**Answered by Jane, Dec 30**

1. *Done-condition and order:* see above.
2. *Where derived meanings are written:* "Separate file for now, but we can revisit later if we think this would be a useful addition to the certificate."
3. *Where the kept script and source positions go:* "a .epiform directory inside the study directory and we could make this the home for any epiform files that are not specifically meant to be read by the user." (The store already lives at `.epiform/store`.) *Replaced for the script and the proof (Jane, Dec 30):* "anything which is written by a human or LLM has a home that lives outside of the run directories. When an epiform command uses such a file, it persists a copy of it to the run directory. The dashboard uses the run directory version as the source of truth." Where source positions go is open again *(Claude: the run folder is the likely place; not decided)*.
4. *Disclaimer text:* "Plain English translations are for illustrative purposes only. Lean code is the actual source of truth."
5. *View 4's information:* "revisit this later since 4 is a nice-to-have."
6. *The store:* "Leave the store out of it for now."
7. *Prior art:* read as a check for libraries and components to build on, not for novelty. Done Dec 30; see "Building blocks".

**Still open**

8. *What the page is built with.* Jane is "open on this", has "some familiarity with using react+redux", and will validate "by interacting with the dashboard itself moreso than through code review". Claude's suggestion is under "Building blocks"; it adds dependencies, which need Jane's word.
9. *How labels get from Lean to the page.* Claude's suggestion is under "Building blocks".
10. *Whether Node is needed to run the page or only to build it.*

## Building blocks

*Claude's suggestions, Dec 30, after a short check of current libraries. The libraries were approved by Jane on Dec 30. Each is added when the view that needs it is built, not before.*

**Front end**
- **React with TypeScript, built with Vite; Redux Toolkit for state.** Jane knows React and Redux. The state that matters is small and shared (selected run, selected operation or claim, words or formula, second run for comparison), which is what one store is good at.
- **React Flow with dagre for the operation row and the two-run comparison.** Its nodes are ordinary React components, so an operation can be a card with text in it. Its documentation recommends dagre for tree-like layouts.
- **Cytoscape.js, used directly, for the full record graph.** It is built for arbitrary graphs. The React wrappers found are thin and their upkeep is unclear, so the suggestion is to mount it by hand.
- **Shiki for showing Python and Lean with marked ranges.** Its `decorations` option marks a range given by start and end line and character, which is the shape source positions will have.
- **KaTeX for drawing formulas**, if the renderer emits mathematics and not plain text.

**Serving**
- A command, `epiform dashboard`, that serves the built page and the study's files as JSON with Python's standard library. No new Python dependency. The page only reads.

**Labels (open question 9)**
- A label is attached to a Lean definition with a tag that carries text. Lean supports tags with a parameter (`ParametricAttribute`), read back with `getParam?`. Declaring the tag is a change under `Core/`.
- For the first version, the program that reads derived meanings out of Lean also reads the labels of the names in them, and writes both to the meanings file. Copying labels into core can follow.
- **One mechanism for both sides (decided, Jane, Dec 30: "I like the idea of claimed meaning using the same labels and drawing rules").** The claimed meaning is a formula too (for `Log1pGeneQuant`, `Real.log (1 + W.geneTPM (G.geneOf 38) p)`). The same labels and drawing rules word it. There is no separate wording per kind.

## What I could not verify

- Whether tidied formulas are short enough to fit a panel. Only the untidied output of one run (`a2-mean`) has been seen.
- Whether a label attached to a Lean definition as a tag can hold free text and be read back as the existing marker tags are.
- What positions Python reports for chained calls split over several lines, and whether reading the calling frame behaves the same under `epiform run`.
- Whether Shiki ships a Lean 4 grammar, and anything about KaTeX; neither was checked on Dec 30.
- That shared operations have identical IDs across two runs, which view 3 relies on. It follows from how IDs are computed and was not compared directly.
- How much dependency information Lean can report cheaply for view 4.
- No estimate of effort has been made for the whole; pieces were estimated in conversation only (extraction one to two hours, tidying two to four, for Jane and Claude together).
