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
