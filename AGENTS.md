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
- Docstrings in NumPy style (`Parameters`, `Returns`, `Raises`, `Attributes`, `Examples` sections) on every module, class and public function. Say what each parameter looks like in practice; give an example where the shape of a value is not obvious.
- `__init__.py` files hold imports and `__all__` only: no class or function definitions.
- The package is cut by kind of object: `python/epiform/{engine,kinds,kb,generate,verify,cli}`.

## Lean conventions

- Lean 4 with Mathlib; the toolchain is pinned in `lean/lean-toolchain`.
- Generated Lean files must be byte-identical for the same input.
- **Layers.** `lean/Epiform/Core/` (tables, verdicts; no science), `Quantity/` (domain-free quantities and their theorems), `Domain/` (a field's names for those quantities), `Source/` (one database's ID systems and files), `Demo/`. A file imports only from its own layer or the layers before it in that order. A violation fails the build.
- **Where a new concept goes.** Ask whether its definition or proof uses anything specific to a field or a database. If not, it belongs in `Quantity/`. If it is a field's name for a general quantity, `Domain/`. If it describes one database's IDs or files, `Source/`.
- **Generality (working version).** Generalize by removing, never by adding. State each definition and theorem with only the assumptions it actually uses. Add no parameter, class or layer that nothing currently uses. Wherever a domain reader will meet a general concept, keep a named concrete version of it. Do not build a taxonomy until it has at least two leaves. Three checks: the concrete case is a one-line specialization; no existing statement or proof got longer; every definition has a current user in the demo or the tests.
- **Outside terms.** When a definition corresponds to a term in an established resource (for example a Reactome class), name that term in the definition's comment.
- **Sums in operation types** are written over sets (`∑ᶠ`, `Set.ncard`), never with `Finset.filter`.

## Decisions

Design decisions are logged in `docs/decisions.md`. Check it before proposing an approach.
