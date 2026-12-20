# Epiform

A formal layer over scientific data analysis. Tables carry their meaning as types, and Lean 4 checks that each step of a pipeline preserves it.

**Status: pre-prototype.** This repository currently holds the approved specification for a small prototype, design documents, and compiled Lean sketches. There is no working tool yet.

## The idea

A column of floats says almost nothing. What a number means comes from the table as a whole: a transcript-level expression table is a function `(sample, transcript) -> TPM`, and a transcript-to-gene map is a function `transcript -> gene` that belongs to one annotation release. Epiform records such meanings as Lean types, has each recorded analysis step compute the meaning of its result, and then asks Lean one question: is the meaning that was computed equal to the meaning that was claimed?

The prototype targets one demo, summing transcript-level TPM to gene level:

- the correct pipeline is certified as gene-level TPM, by a theorem;
- joining quantifications from one GENCODE release against a map from another fails at the join;
- taking the mean instead of the sum is reported as contingent, with a theorem that says exactly when the mean would have been right;
- the certificate separates what was proved, what was checked at run time, and what was assumed.

Epiform does not prove anything about nature. A certified result is valid up to its stated assumptions, and the assumptions are listed.

## What is new and what is not

The mathematics of aggregating along a classification map is prior art (Gelsema, *The Logic of Aggregated Data*, 2019; the summarizability literature). Typing tables by their keys is prior art (Karayannidis, *Grain Theory*, 2026). What we have not found elsewhere is the combination: machine-checked meanings for the values of recorded scientific pipelines, tied to data releases, with a library of known-wrong results. See `docs/prior-art/`. That search was limited (a few hours, mostly from summaries), so treat this as a claim to be tested.

## Layout

```
docs/specs/        the approved prototype specification (the contract)
docs/vision.md     long-term design and decisions (working draft)
docs/plans/        the plan from spec to working prototype
docs/prior-art/    prior-art notes
docs/decisions.md  dated decision log
lean/              the Lean core (under review) and a hand-written demo
lean-sketches/     compiled Lean 4 sketches that tested the idea
python/epiform/    Python package (empty skeleton)
kb/                knowledge-base seed and releases (empty)
examples/          example studies (empty)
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

## License

MIT. See `LICENSE`.
