"""Running Lean and assembling certificates."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class LeanOutcome:
    """What Lean said about a study's generated file and proof file.

    ``ok``: both files compiled, the proof file added no axioms of its own and
    did not restate a goal. ``output``: Lean's messages, as printed.
    ``axioms``: the axioms the proof file's theorems depend on, sorted.
    ``failed_definition``: when the generated file does not compile, the name
    of the first definition with an error (for example ``t_join``).
    """

    ok: bool
    output: str
    axioms: tuple[str, ...]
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
