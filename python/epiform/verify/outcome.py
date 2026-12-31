"""What Lean reports about a study's files, as values."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Origin:
    """Where a name used by a proof is declared, as Lean reports it.

    Attributes
    ----------
    name : str
        The full name, for example
        ``"Epiform.RnaMolecules.groupSum_txTPM_eq_geneTPM"`` or ``"propext"``.
    kind : str
        ``"theorem"``, ``"axiom"``, ``"definition"`` or ``"other"``.
    module : str or None
        The Lean module that declares it, for example
        ``"Epiform.Domain.Rna.Tpm"``.
    source : str
        Which body of files that module belongs to: ``"proof-file"``,
        ``"generated-file"``, ``"epiform-library"``, ``"mathlib"``,
        ``"lean"`` (Lean's own library) or ``"other"``.
    """

    name: str
    kind: str
    module: str | None
    source: str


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
    origins : tuple of Origin
        Where the theorem itself, the goal it proves, the labelled theorems
        and the axioms above are declared. Empty when Lean was not asked.
    """

    name: str
    shape: str
    goal: str | None
    condition: str | None
    meaning_theorems: tuple[str, ...]
    known_wrong_theorems: tuple[str, ...]
    axioms: tuple[str, ...]
    origins: tuple[Origin, ...] = ()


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
class TableMeaning:
    """What Lean derived for one table of the generated file.

    Each of the four parts is given twice: tidied for reading, and exactly
    as Lean derived it. Tidying is done by Lean and uses only steps Lean
    checks: reducing projections of explicit pairs, and rewriting with the
    theorems ``true_and`` and ``Set.mem_ofPred_eq``.

    Attributes
    ----------
    definition : str
        The Lean definition, for example ``"Study.tx2gene_demo.t_join"``.
    keys : str
        The type of a row's key, for example ``"Sample × G.TxId 38"``.
    values : str
        The type of a row's value, for example ``"ℚ × G.GeneId 38"``.
    rows : str
        Which keys have a row, as a predicate, for example ``"fun x => True"``.
    meaning : str
        What the value at a key is, for example
        ``"fun k => (W.txTPM k, G.geneOf 38 k.2)"``.
    as_derived : tuple of (str, str)
        The same four parts, untidied, as ``("keys", ...)``, ``("meaning",
        ...)``, ``("rows", ...)``, ``("values", ...)``.
    structure : str
        The four tidied parts again, as JSON text: under each of ``keys``,
        ``values``, ``rows`` and ``meaning`` a tree of nodes, each with
        ``kind`` (for example ``"sum"``, ``"named"``, ``"fun"``) and
        ``lean`` (the node as Lean prints it). A shape Lean has no case
        for is a node of kind ``"lean"``.
    """

    definition: str
    keys: str
    values: str
    rows: str
    meaning: str
    as_derived: tuple[tuple[str, str], ...]
    structure: str = "{}"


@dataclass(frozen=True)
class ClaimedMeaning:
    """What a goal of the generated file claims its table means.

    Attributes
    ----------
    goal : str
        The goal, for example ``"Study.tx2gene_demo.Goal_claim"``.
    claimed : str
        The claimed meaning, tidied, for example
        ``"fun p => Real.log (1 + ↑(W.geneTPM (G.geneOf 38) p))"``.
    as_written : str
        The same, untidied.
    structure : str
        The tidied claimed meaning as a tree of nodes, as JSON text; see
        `TableMeaning`.
    """

    goal: str
    claimed: str
    as_written: str
    structure: str = "{}"


@dataclass(frozen=True)
class ConditionShape:
    """The condition a characterization theorem states, with its structure.

    Attributes
    ----------
    theorem : str
        The theorem of the proof file, for example
        ``"Study.tx2gene_demo.claim_characterized"``.
    lean : str
        The condition as Lean prints it, the same text the certificate holds.
    structure : str
        The condition as a tree of nodes, as JSON text; see `TableMeaning`.
    """

    theorem: str
    lean: str
    structure: str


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
    meanings : tuple of TableMeaning
        What Lean derived for each table, in the order of the generated
        file. When the generated file does not compile, the tables before
        the first definition with an error.
    claimed : tuple of ClaimedMeaning
        What each goal claims. Empty when the generated file does not
        compile.
    conditions : tuple of ConditionShape
        The condition of each characterization theorem in the proof file.
    """

    ok: bool
    output: str
    statements: tuple[ProvedStatement, ...]
    failed_definition: str | None
    rows_covered: tuple[RowsCovered, ...]
    meanings: tuple[TableMeaning, ...] = ()
    claimed: tuple[ClaimedMeaning, ...] = ()
    conditions: tuple[ConditionShape, ...] = ()
