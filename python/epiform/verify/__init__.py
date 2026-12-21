"""Running Lean and assembling certificates."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ProvedStatement:
    """What Lean reports about one theorem of a proof file.

    Nothing here is read from comments.

    Attributes
    ----------
    name : str
        The theorem's full name, for example
        ``"Study.tx2gene_demo.goal_claim"``.
    shape : str
        Read from the statement: ``"goal"`` when it is a goal of the
        generated file, ``"characterizes"``, ``"falsifies"``, or ``"other"``
        (a helper lemma).
    goal : str or None
        For shape ``"goal"``, the name of the goal it proves.
    condition : str or None
        For shape ``"characterizes"``, the condition as Lean prints it.
    meaning_theorems : tuple of str
        The library theorems labelled ``meaning_theorem`` that the proof
        uses, following helper lemmas and stopping at a labelled theorem.
        Sorted.
    known_wrong_theorems : tuple of str
        The same for the label ``known_wrong``. Sorted.
    axioms : tuple of str
        The axioms the proof depends on. Sorted.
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

    Attributes
    ----------
    ok : bool
        Both files compiled, and the proof file added no axioms of its own
        and did not restate a goal.
    output : str
        Lean's messages, as printed.
    statements : tuple of ProvedStatement
        One entry per theorem of the proof file, in file order.
    failed_definition : str or None
        When the generated file does not compile, the name of the first
        definition with an error, for example ``"t_join"``.
    """

    ok: bool
    output: str
    statements: tuple[ProvedStatement, ...]
    failed_definition: str | None


def check_lean(generated: str, proof: str | None, lean_dir: Path) -> LeanOutcome:
    """Compile a generated file, and its proof file if there is one.

    Parameters
    ----------
    generated : str
        The text of the generated Lean file.
    proof : str or None
        The text of the proof file; ``None`` when there is none.
    lean_dir : Path
        The Lean package the files are checked against (the repository's
        ``lean/``). Nothing is written inside it.

    Returns
    -------
    LeanOutcome
        What Lean said.
    """
    raise NotImplementedError


def build_certificate(
    record_jsonld: str, generated: str, proof: str | None, outcome: LeanOutcome
) -> dict[str, object]:
    """Assemble the certificate of a run.

    Parameters
    ----------
    record_jsonld : str
        The text of the run record.
    generated : str
        The text of the generated Lean file.
    proof : str or None
        The text of the proof file; ``None`` when there is none.
    outcome : LeanOutcome
        What Lean said about the two files.

    Returns
    -------
    dict of str to object
        The certificate (``docs/interfaces.md``, section 7) as JSON data.
    """
    raise NotImplementedError
