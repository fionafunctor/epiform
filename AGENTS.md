# Rules for coding agents

Read this before changing anything. The contract for the prototype is `docs/specs/2026-12-10-toy-prototype.md`. If this file and the spec disagree, the spec wins. If the spec is unclear or silent, stop and ask; do not guess.

## Hard rules

1. **Never edit, delete, skip or weaken a test** to make it pass. If a test looks wrong, stop and say why.
2. **Never add `sorry`, `axiom`, `unsafe` or `native_decide` to Lean code.**
3. **Do not edit anything under `lean/Epiform/Core/`** (once it exists) or `lean-sketches/`. Changes there are made only with the maintainer's review.
4. **Do not change the spec, golden files or interface documents.** Propose the change in words instead.
5. **Lean never sees data.** No data values, row counts or file contents go into generated Lean. Run-time checks happen in Python and reach Lean only as recorded facts.
6. Do one task at a time. A task is done when its named test passes and `uv run pytest` and `uv run mypy` are clean.
7. Do not add a dependency without asking.

## Python conventions

- Python 3.12+, managed with `uv`. Never use the system Python or `pip` directly.
- `mypy --strict` must pass. No `Any` and no `# type: ignore` without a comment giving the reason.
- PEP 8. Functional core: pure functions over immutable values (frozen dataclasses, tuples). Object-oriented classes only as a thin facade over that core.
- Polars only (eager `DataFrame`). No pandas.
- The package is cut by kind of object: `python/epiform/{engine,kinds,kb,generate,verify,cli}`.

## Lean conventions

- Lean 4 with Mathlib; the toolchain is pinned in `lean-toolchain`.
- Generated Lean files must be byte-identical for the same input.

## Decisions

Design decisions are logged in `docs/decisions.md`. Check it before proposing an approach.
