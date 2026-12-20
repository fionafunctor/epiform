# Plan: from the approved spec to a working prototype
Status: reviewed by Jane (Dec 14, 2026)

*Update, Dec 14: the repository exists and the first commit is in. Where the first commit differs from sections 3 and 4 below: the license is MIT (Jane), the Lean sketches are in `lean-sketches/meaning-tags/` unchanged, and the files were pushed directly from the project. The project was renamed from Maceratus to Epiform on Dec 14, and the import shorthand is `ef`.*

Contract: `docs/specs/2026-12-10-toy-prototype.md`, approved by Jane on Dec 13, 2026. This plan says how and in what order; it adds no requirements. Where it conflicts with the spec, the spec wins.

## 1. Fixed points (from Jane, Dec 13)
- **By Jan 7:** a working prototype in a **public** repository. A recorded demo is a nice-to-have for the two-minute video.
- **Time:** about 40 hours a week, which also has to cover the application answers and the video. Dec 14 to Jan 7 is 24 days, roughly 135 hours. This plan reserves 35 of them for the application and video, leaving about 100 for the build.
- **Budget:** under $300 if possible; quality matters.
- **Machine:** Omarchy (Arch), 30 GB memory, 875 GB free. git, Python and uv installed. Lean not yet installed.
- **Jane's role:** reads and approves the Lean core; stays closest to the Lean core and to how information passes wrappers → KG and KG → Lean. Needs a Lean 4 brush-up (phantom types and similar).
- **Repository:** public from the first commit, under the `fionafunctor` GitHub account, named `epiform`.
- **mempalace:** a convenience; not a constraint on the plan.

## 2. Tools and who does what
| Where | Used for | Why |
|---|---|---|
| **This project (Fable, paid separately)** | Decisions with Jane; the Lean core; golden files and interface contracts; review of load-bearing changes; keeping this plan honest | The scarce, expensive resource. Used where a mistake is costly and hard to see. |
| **opencode + OpenRouter, on Jane's machine** | Day-to-day implementation with a cheaper model; the build-and-test loop (uv, pytest, `lake build`) | Pay per token, cost tracking, easy model switching. The code has to run where Lean and Polars are installed. |
| **Claude (Sonnet) under the Pro plan** | Middle-difficulty tasks and a second review, when the daily allotment allows | Already paid for. |

- **Sync between the three is the GitHub repository and nothing else.** The cloud machine behind this project loses its files and has restricted network access, so nothing is developed here that isn't pushed or saved to the project folder.
- This project can read the repository once Jane connects GitHub and the repository is attached to the project. Until then, files move through the project folder and Jane's linked computer.
- *Not verified:* how the Pro plan meters Sonnet in the desktop app versus Claude Code, and what a session in this project costs. Section 7 treats both as unknowns.

### Which model for which kind of task
| Task kind | Model | Rule |
|---|---|---|
| Lean core, known-wrong library, proof files | Fable (here) | Jane reads every line before it merges. No other model edits `lean/Epiform/Core`. |
| Interface contracts and golden files | Fable (here), Jane approves | These are the "how information passes" parts. |
| Generator (KG → Lean), KG integration, run ledger and content-addressed IDs | Sonnet or a strong OpenRouter model; reviewed here | Load-bearing. Tests and golden files decide, then review. |
| Wrappers (Frame facade), CLI, downloads and checksums, KB seeding scripts, CI config, README | Cheaper model (e.g. DeepSeek V4 Pro) in opencode | Must turn named tests green without editing them. |
| Risk tests in phase 0 | Cheaper model or Sonnet | Throwaway scripts; only the findings are kept. |

Prices checked Dec 13 (per million tokens, input / output): Fable 5.2 $8 / $40; Opus 5.5 $4 / $20; Sonnet 5.5 $2 / $10; DeepSeek V4 Pro on OpenRouter roughly $0.20 to $1.70 / $0.40 to $3.40 depending on provider. Sources: platform.claude.com/docs/en/about-claude/pricing and openrouter.ai/deepseek/deepseek-v4-pro/pricing.

## 3. Documents: what lives where, and how they stay in sync
**Rule: every document has one home. After the first commit, the repository is the home for anything a coding model must read.**

| Document | Home | Notes |
|---|---|---|
| Approved spec, this plan, interface contracts, decision log | Repository `docs/` | Changed only by commits. A spec change needs Jane's approval and a dated entry in an "Amendments" section. |
| Vision doc | Repository `docs/vision.md`, **after Jane skims it for anything not meant to be public** | It was written as a private working draft. |
| Prior-art notes (`prior-art-lean-formal.md`, `grain-theory-comparison.md`) | Repository `docs/prior-art/` | The README's claims cite them. |
| Lean sketches (`Basic`, `Gtf`, `Spike`) | Repository `lean/Sketches/` | Kept as the record of what was tested; the core is written fresh in phase 1. |
| Astera research and pitch notes, application drafts, hunch notes, the three source documents, the spec review of Dec 11 | Project folder only | Private or historical. |

- **Sync strategy: one direction.** When a file moves to the repository, its copy in the project folder is replaced by a one-line pointer to the repository path. Nothing is edited in two places.
- **Decisions made in chat** are written to `docs/decisions.md` in the repository in the same session (date, decision, Jane's words where given). That is how a model in opencode learns what was decided here.
- `AGENTS.md` at the repository root holds the rules for coding models (section 5, phase 1e). opencode reads it; a `CLAUDE.md` that points to it serves Claude Code.

## 4. The repository and its first commit
**When:** phase 0, before any code, right after Lean builds the sketches on Jane's machine.

**How:** Jane creates the empty public repository `fionafunctor/epiform` on GitHub. The first-commit contents are prepared here, copied to a folder on her machine, and she commits and pushes. (This project can only create private repositories, so the creation step is hers.)

**First commit contains**
```
README.md            what it is, status ("pre-prototype"), the claim and the prior art, how to build the sketches
LICENSE              MIT (decided by Jane, Dec 14)
AGENTS.md, CLAUDE.md rules for coding models (first version)
.gitignore
docs/specs/2026-12-10-toy-prototype.md      approved spec
docs/plans/2026-12-13-prototype-plan.md     this plan
docs/decisions.md                           starts with the Dec 12-13 decisions
docs/prior-art/                             the two prior-art notes
docs/vision.md                              only if Jane has cleared it
lean/                lakefile, lean-toolchain, Sketches/{Basic,Gtf,Spike}.lean
pyproject.toml       uv project, Python package skeleton, mypy strict, pytest
python/epiform/    empty package tree from the spec (engine, kinds, kb, generate, verify, cli)
kb/, examples/       empty, with a README line each
```
No generated code and no half-working features. The first commit builds (`lake build` on the sketches, `uv run pytest` with zero tests).

## 5. Phases
Hours are for Jane; "sessions" are working sessions in this project. All estimates are guesses.

### Phase 0: setup and risk tests (Dec 14-15, about 8 hours, 1 session)
- Install Lean (elan), then build the three sketches locally. *This checks something not yet verified: that they build outside the cloud machine.*
- Create the repository and make the first commit (section 4). Connect GitHub to this project and attach the repository.
- Three risk tests, each a throwaway script whose finding is written to `docs/decisions.md`:
  1. **Polars:** can the wrappers capture what they need from `join` and `group_by(...).agg(...)` on eager frames (keys, aggregation, column names)?
  2. **Graph store:** does pyoxigraph load a JSON-LD run record into a named graph and return it by query?
  3. **GENCODE:** download the release 19 and 38 GTFs, record checksums, and confirm that every transcript row carries `gene_id` and `transcript_id`.
- **Gate:** if a test fails, the fallback is decided here before any task is handed out.

### Phase 1: contracts (Dec 16-19, about 25 hours, 3 sessions)
Written here, read and approved by Jane. This is where her time matters most.
- **1a. Lean core v0** in `lean/Epiform/Core/`: the table type with a domain condition (so a filter is a restriction, as Jane decided), the operations (load, filter, select, lookup join, group-by sum and mean), the quantities (share, TPM), the GENCODE annotation types, the sum theorem, the mean characterization, and the known-wrong registry. Comes with a **reading guide** for Jane (phantom parameters, dependent functions, finite sums), so the review doubles as her brush-up.
- **1b. Golden files** in `examples/tx2gene/golden/` for cases A1, A2 and A3: the run record, the generated Lean file, the proof file, and the certificate. For A3, the expected failure.
- **1c. Interface contracts** in `docs/interfaces.md`: the RDF vocabulary and IRI scheme, the shape of each recorded event, `study.toml`, the certificate schema, and the table mapping each covered Polars step to one Lean operation.
- **1d. Acceptance tests**, all failing at first: one per case I1-I6 and A1-A3, plus the record properties P4-P6 and P12 (generated file byte-identical to the golden one).
- **1e. Rules and checks:** `AGENTS.md` (strict typing, PEP 8, functional core; never edit or weaken a test; never add a Lean axiom or `sorry`; never touch `Core`; stop and ask when the spec or a contract is unclear) and CI (mypy, pytest, `lake build` with the Mathlib cache).
- **Gate:** Jane has read the core and the contracts and says they match what she means.

### Phase 2: thinnest end-to-end path (Dec 20-23, about 20 hours, 1-2 sessions for review)
Goal: case **A1** green from a clean checkout. Tasks, each sized for one coding session and each closed by a named test:
1. Run ledger and content-addressed IDs (`engine/`).
2. `ef.load` with exact-checksum identification and the KB lookup.
3. Frame facade for the five steps A1 needs.
4. Staging record writer (JSON-LD) matching the golden record.
5. Integration into the graph store.
6. Generator: study graph → `Study_A1.lean`, byte-identical to golden.
7. Verify step: `lake build` with the saved proof file, then the certificate.
- Tasks 1, 5 and 6 are load-bearing and are reviewed here before merging.

### Phase 3: bad twins and remaining properties (Dec 24-29, about 25 hours, 2 sessions)
- A3 and I1 (release mismatch), with the error naming both releases.
- A2 (the mean): contingent (word changed from "refuted" on Dec 19), citing the known-wrong theorem; the verdicts (M9) on the certificate.
- I2-I6, and the run-time checks P2 and P3 (missing coverage → uncertified).
- The catch-all for uncovered operations (M2, P10) and escapes (P11).

### Phase 4: demo and release (Dec 30-Jan 3, about 15 hours, 1 session)
- One command runs the whole demo from a clean checkout.
- README states what is shown, what is assumed, and the prior art (Grain Theory, Gelsema, summarizability).
- Record the terminal demo for the video.
- Nice-to-haves, only if the required list is green, in this order: A8 (key-dropping projection), A4 (summed log), A5/A6 (gene-level vs transcript-level filter), A7 (estimate flag), A9 (conditional certificate).

### Throughout: application and video (35 hours reserved; Jan 4-6 kept free of build work)

## 6. Decision points
- **Dec 15:** risk-test results. Any fallback is chosen here.
- **Dec 19:** Jane's sign-off on the Lean core and contracts. Nothing is delegated before it.
- **Dec 23:** is A1 green? If not, Jane decides what "by Jan 7" means: the options are to cut I3-I6 and the record-property tests from the Jan 7 target (stating so in the README), or to spend application hours.
- **Dec 29:** freeze. After this, only fixes and the demo.

## 7. Budget sketch (under $300)
| Item | Guess |
|---|---|
| Sessions in this project (about 8-9 across the phases) | the largest and least known item |
| OpenRouter, cheaper model for implementation | $20-50 |
| OpenRouter or plan allotment, stronger model for load-bearing tasks | $30-60 |
| Reserve | whatever remains |

The cost of a session here is not known to this plan. Jane should note what phase 0 costs and the session count for later phases should be cut or kept accordingly.

## 8. What I could not verify
- That the sketches build on Jane's machine, and how long Mathlib takes there.
- The three phase 0 risks.
- How the Pro plan meters usage, what sessions here cost, and whether this project can attach a public repository under the `fionafunctor` account.
- Whether a cheaper model can implement the wrappers and CLI from tests and golden files without heavy correction. Phase 2 task 3 is the first real test of that.
- Every hour and date in this plan. None rests on a measurement.
- Whether the vision doc contains anything not meant to be public.
