"""Running Lean and assembling certificates."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ProvedStatement:
    """What Lean reports about one theorem of a proof file.

    Nothing here is read from comments. ``shape`` is read from the statement:
    ``"goal"`` when it is a goal of the generated file (then ``goal`` names
    it), ``"characterizes"``, ``"falsifies"``, or ``"other"`` (a helper
    lemma). ``condition`` is the text Lean prints for the condition of a
    characterization. ``meaning_theorems`` and ``known_wrong_theorems`` are
    the labelled library theorems the proof uses, following helper lemmas and
    stopping at a labelled theorem, sorted. ``axioms`` is sorted.
    """

    name: str
    shape: str
    goal: str | None
    condition: str | None
    meaning_theorems: tuple[str, ...]
    known_wrong_theorems: tuple[str, ...]
    axioms: tuple[str, ...]


@dataclass(frozen=True)
class LeanOutcome:
    """What Lean said about a study's generated file and proof file.

    ``ok``: both files compiled, the proof file added no axioms of its own and
    did not restate a goal. ``output``: Lean's messages, as printed.
    ``statements``: one entry per theorem of the proof file, in file order.
    ``failed_definition``: when the generated file does not compile, the name
    of the first definition with an error (for example ``t_join``).
    """

    ok: bool
    output: str
    statements: tuple[ProvedStatement, ...]
    failed_definition: str | None


def check_lean(generated: str, proof: str | None, lean_dir: Path) -> LeanOutcome:
    """Compile a generated file, and its proof file if there is one.

    ``lean_dir`` is the Lean package the files are checked against (the
    repository's ``lean/``). Nothing is written inside it.
    """
    raise NotImplementedError


def build_certificate(
    record_jsonld: str, generated: str, proof: str | None, outcome: LeanOutcome
) -> dict[str, object]:
    """Return the certificate (``docs/interfaces.md``, section 7) as JSON data."""
    raise NotImplementedError
