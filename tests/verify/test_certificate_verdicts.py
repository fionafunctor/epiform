"""Verdicts the golden files do not show."""

from pathlib import Path

from epiform.verify import LeanOutcome, ProvedStatement, build_certificate

GOLDEN = Path(__file__).parents[2] / "examples" / "tx2gene" / "golden" / "a1"
RECORD = (GOLDEN / "run.jsonld").read_text(encoding="utf-8")
GENERATED = (GOLDEN / "lean" / "Study_tx2gene_demo.lean").read_text(encoding="utf-8")
PROOF = (GOLDEN / "lean" / "Study_tx2gene_demo_Proof.lean").read_text(encoding="utf-8")


def verdict(outcome: LeanOutcome) -> object:
    outputs = build_certificate(RECORD, GENERATED, PROOF, outcome)["outputs"]
    assert isinstance(outputs, list) and len(outputs) == 1
    return outputs[0]["verdict"]


def statement(shape: str, goal: str | None, axioms: tuple[str, ...] = ()) -> ProvedStatement:
    return ProvedStatement("Study.tx2gene_demo.t", shape, goal, None, (), (), axioms)


def test_a_rejected_proof_file_certifies_nothing() -> None:
    proved = statement("goal", "Study.tx2gene_demo.Goal_claim", ("sorryAx",))
    assert verdict(LeanOutcome(False, "", (proved,), None, ())) == "undetermined"


def test_a_theorem_about_something_else_certifies_nothing() -> None:
    assert verdict(LeanOutcome(True, "", (statement("other", None),), None, ())) == "undetermined"
    other_goal = statement("goal", "Study.tx2gene_demo.Something")
    assert verdict(LeanOutcome(True, "", (other_goal,), None, ())) == "undetermined"


def test_a_falsification_is_reported() -> None:
    assert verdict(LeanOutcome(True, "", (statement("falsifies", None),), None, ())) == "falsified"


def test_origins_are_listed_in_a_fixed_order_and_only_as_lean_reported_them() -> None:
    """The certificate repeats Lean's origins: proof, goal, labelled theorems, axioms."""
    from epiform.verify import Origin

    goal = "Study.tx2gene_demo.Goal_claim"
    reported = (
        Origin("propext", "axiom", "Init.Core", "lean"),
        Origin("Some.Library.theorem", "theorem", "Mathlib.Some.File", "mathlib"),
        Origin(goal, "definition", "Study_tx2gene_demo", "generated-file"),
        Origin("Study.tx2gene_demo.t", "theorem", "Study_tx2gene_demo_Proof", "proof-file"),
    )
    proving = ProvedStatement("Study.tx2gene_demo.t", "goal", goal, None,
                              ("Some.Library.theorem",), (), ("propext", "Quot.sound"), reported)
    outputs = build_certificate(
        RECORD, GENERATED, PROOF, LeanOutcome(True, "", (proving,), None, ()))["outputs"]
    assert isinstance(outputs, list)
    (entry,) = outputs[0]["proved"]
    assert [(o["name"], o["from"]) for o in entry["origins"]] == [
        ("Study.tx2gene_demo.t", "proof-file"), (goal, "generated-file"),
        ("Some.Library.theorem", "mathlib"), ("propext", "lean")]  # Quot.sound: not reported, not invented
    assert entry["origins"][2] == {"name": "Some.Library.theorem", "kind": "theorem",
                                   "module": "Mathlib.Some.File", "from": "mathlib"}
