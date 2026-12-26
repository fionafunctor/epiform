"""What Lean reports about a study's files, as values."""

from dataclasses import dataclass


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
class RowsCovered:
    """The rows an output has, as Lean states them.

    Attributes
    ----------
    goal : str
        The goal the output belongs to, for example
        ``"Study.tx2gene_demo.Goal_claim"``.
    of : str
        The Lean expression for the output's domain, for example
        ``"(Study.tx2gene_demo.t_group G W quant gtf).dom"``.
    lean : str
        That domain as Lean prints it, with projections of explicit pairs
        reduced: a predicate on keys.
    """

    goal: str
    of: str
    lean: str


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
    rows_covered : tuple of RowsCovered
        For each goal of the generated file, the rows its output covers, as
        Lean prints them. Empty when the generated file does not compile.
    """

    ok: bool
    output: str
    statements: tuple[ProvedStatement, ...]
    failed_definition: str | None
    rows_covered: tuple[RowsCovered, ...]
