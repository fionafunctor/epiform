# Epiform

A formal layer over scientific data analysis. Tables carry their meaning as types, and Lean 4 checks that each step of a pipeline preserves it.

**Status: prototype.** One demo runs end to end: a notebook is recorded, Lean checks the meaning of its result, and a certificate is written. It covers that demo and little else; `docs/postponed.md` lists the real problems the demo steps around.

## The idea

A column of floats says almost nothing. What a number means comes from the table as a whole: a transcript-level expression table is a function `(sample, transcript) -> TPM`, and a transcript-to-gene map is a function `transcript -> gene` that belongs to one annotation release. Epiform records such meanings as Lean types, has each recorded analysis step compute the meaning of its result, and then asks Lean one question: is the meaning that was computed equal to the meaning that was claimed?

The prototype targets one demo with one goal: from transcript-level TPM, compute `log1p` of gene-level TPM. One script does it correctly and three do not:

- the correct pipeline (join to the transcript-to-gene map, sum by gene, then `log1p`) is certified, by a theorem;
- taking the mean instead of the sum is reported as contingent, with a theorem that says exactly when the mean would have been right;
- joining quantifications from one GENCODE release against a map from another fails at the join;
- taking `log1p` before the sum instead of after is reported as contingent too, by a theorem that rests on what Mathlib knows about logarithms: a sum of logarithms is the logarithm of a product;
- the certificate separates what was proved, what was checked at run time, and what was assumed.

Epiform does not prove anything about nature. A certified result is valid up to its stated assumptions, and the assumptions are listed.

## What is new and what is not

The mathematics of aggregating along a classification map is prior art (Gelsema, *The Logic of Aggregated Data*, 2019; the summarizability literature). Typing tables by their keys is prior art (Karayannidis, *Grain Theory*, 2026). What we have not found elsewhere is the combination: machine-checked meanings for the values of recorded scientific pipelines, tied to data releases, with a library of known-wrong results. See `docs/prior-art/`. That search was limited (a few hours, mostly from summaries), so treat this as a claim to be tested.

## Running the demo

Requires [uv](https://docs.astral.sh/uv/) and [elan](https://github.com/leanprover/elan). Build the Lean package once (the first command downloads a prebuilt Mathlib):

```
uv sync
cd lean && lake exe cache get && lake build && cd ..
```

Then, inside the demo study, one stage at a time. Each stage leaves a file you can open.

```
cd examples/tx2gene
uv run epiform fetch                   # GENCODE 19 and 38 into data/, checked against published checksums
uv run python make_quant.py            # an invented quant table for release 38 transcripts

uv run python scripts/a1_good.py       # the run: writes runs/a1-good/record.jsonld and keeps a copy of the script there
uv run epiform integrate a1-good       # the record into the study's store
uv run epiform generate a1-good        # writes runs/a1-good/Study_tx2gene_demo.lean: definitions and goals, no proofs

# Here a person or a model writes a proof file against the generated file.
# The demo's proof files were written beforehand and are kept in git.

uv run epiform verify a1-good --proof proofs/a1-good.lean
                                       # runs Lean on both files; writes runs/a1-good/certificate.json and keeps a copy of the proof there
```

No Epiform command writes a proof. `verify` only checks the proof file it is given (it never looks for one: without `--proof`, no proof is checked). Run with no proof file, `verify` is a first check worth making before a proof is written: if Lean rejects the generated file the verdict is `failed` and no proof can help, and `generate` says to make this check. With no proof file and a generated file Lean accepts, the verdict is `undetermined`, and `verify` says that a proof file has to be written: nothing is certified.

The last four commands also exist as one, for convenience: `uv run epiform run scripts/a1_good.py --proof proofs/a1-good.lean`. Without `--proof` it checks no proof.

`verify` prints a report of the certificate (what Lean proved, what was checked on the data, what is assumed) ending in `verdict: certified`. `uv run epiform show a1-good` prints it again. All four scripts claim the same thing, `log1p` of gene-level TPM. The others go the same way:

| Script | Run name | What differs | Verdict |
| --- | --- | --- | --- |
| `scripts/a1_good.py` | `a1-good` | join, sum by gene, then `log1p` | `certified` |
| `scripts/a2_mean.py` | `a2-mean` | mean in place of sum | `contingent`, with the condition under which the mean would be right |
| `scripts/a3_release_19.py` | `a3-release-19` | the map comes from GENCODE 19 | `failed`: Lean rejects the join, naming both releases |
| `scripts/a4_log1p.py` | `a4-log1p` | `log1p` before the sum, not after | `contingent`: a sum of logarithms is the logarithm of a product, so the claim holds only where at most one transcript of the gene has a nonzero TPM |

Everything a run produces is in one folder, `runs/<run>/`: the record, the generated Lean file, Lean's output and the certificate, with a copy of the script and of the proof file as they were when used. Two more files there feed the dashboard: `positions.json` (where in the script each step was written) and `meanings.json` (what Lean derived for each table, as Lean text and as a structure the dashboard draws in plain words; the words are illustrative, the Lean is the source of truth). Files written by a person or a model live outside it: the scripts in `scripts/`, the proof files in `proofs/` (`proofs/<run>.lean`, written beforehand and kept in git). A run name can be used once: to run a script again, delete its folder in `runs/` first.

## The dashboard

A read-only page that shows a study's runs: for each run, its files in the order the stages make them, who writes each, and the raw file on a click. Below that, the run's operations as a pipeline ending in the claim: choosing one shows its lines in the script, the meaning Lean derived before it and after it; choosing the claim shows the derived meaning beside the claimed one. It is being built view by view (`docs/specs/2026-12-29-run-dashboard.md`).

```
cd dashboard && npm ci && npm run build     # once, and after the page's source changes; needs Node 22
cd ../examples/tx2gene
uv run epiform dashboard                    # then open http://127.0.0.1:8765
```

The page listens on this machine only and writes nothing. Press "Read again" after running a stage.

## Layout

```
docs/specs/        the approved prototype specification (the contract) and the dashboard's
dashboard/         the dashboard's page (React, TypeScript); built into the Python package
docs/interfaces.md the formats that pass between the parts
docs/postponed.md  problems put off until after the demo
docs/decisions.md  dated decision log
docs/vision.md     long-term design and decisions (working draft)
docs/plans/        the plan from spec to working prototype
docs/prior-art/    prior-art notes
lean/              the Lean library: tables, verdicts, quantities, GENCODE
lean-sketches/     compiled Lean 4 sketches that tested the idea
python/epiform/    the Python package: wrappers, record, core, generator, verify, command
examples/tx2gene/  the demo study and its golden files
```

Some documents refer to private working notes that are not in this repository.

## Building the Lean sketches

Requires [elan](https://github.com/leanprover/elan).

```
cd lean-sketches/meaning-tags
lake exe cache get
lake build Meaning.Basic Meaning.Gtf Meaning.Spike
```

The first command downloads a prebuilt Mathlib. The build prints a few expected messages from `#check_failure` commands; those are the cases Lean is meant to reject.

## Python

Requires [uv](https://docs.astral.sh/uv/).

```
uv sync
uv run pytest
uv run mypy
```

The tests run Lean and read the demo's input files, so do the two setup steps under "Running the demo" (build the Lean package; `fetch` and `make_quant.py`) first. The whole suite takes several minutes.

## License

MIT. See `LICENSE`.
