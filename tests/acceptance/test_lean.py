"""Lean's verdict on the golden Lean files (spec M3, M5, M6, P1, P12)."""

from epiform.verify import check_lean

from .conftest import LEAN_DIR, golden_text

STANDARD_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}
GENERATED = "lean/Study_tx2gene_demo.lean"
PROOF = "lean/Study_tx2gene_demo_Proof.lean"


def test_a1_is_proved_from_the_labelled_sum_theorem() -> None:
    outcome = check_lean(golden_text("a1", GENERATED), golden_text("a1", PROOF), LEAN_DIR)
    assert outcome.ok
    assert outcome.failed_definition is None
    (statement,) = outcome.statements
    assert statement.shape == "goal"
    assert statement.goal == "Study.tx2gene_demo.Goal_claim"
    assert statement.meaning_theorems == ("Epiform.RnaMolecules.groupSum_txTPM_eq_geneTPM",)
    assert set(statement.axioms) <= STANDARD_AXIOMS


def test_a2_is_characterized_by_the_known_wrong_theorem() -> None:
    outcome = check_lean(golden_text("a2", GENERATED), golden_text("a2", PROOF), LEAN_DIR)
    assert outcome.ok
    (statement,) = outcome.statements
    assert statement.shape == "characterizes"
    assert statement.known_wrong_theorems == ("Epiform.KnownWrong.log1p_mean_txTPM_eq_log1p_geneTPM_iff",)
    assert statement.condition is not None and "ncard = 1" in statement.condition
    assert set(statement.axioms) <= STANDARD_AXIOMS


def test_a3_fails_at_the_join_naming_both_releases() -> None:
    outcome = check_lean(golden_text("a3", GENERATED), None, LEAN_DIR)
    assert not outcome.ok
    assert outcome.failed_definition == "t_join"
    assert "G.TxId 19" in outcome.output
    assert "G.TxId 38" in outcome.output


def test_a_proof_file_that_adds_an_axiom_is_rejected() -> None:
    proof = golden_text("a1", PROOF).replace(
        "end Study.tx2gene_demo", "axiom cheat : False\n\nend Study.tx2gene_demo"
    )
    assert "axiom cheat" in proof
    assert not check_lean(golden_text("a1", GENERATED), proof, LEAN_DIR).ok


def test_a_proof_file_with_sorry_is_rejected() -> None:
    proof = golden_text("a1", PROOF)
    start = proof.index("  rintro")
    end = proof.index("\n\nend Study.tx2gene_demo")
    cheating = proof[:start] + "  sorry" + proof[end:]
    assert not check_lean(golden_text("a1", GENERATED), cheating, LEAN_DIR).ok


def test_a_proof_file_that_restates_a_goal_is_rejected() -> None:
    proof = golden_text("a1", PROOF).replace(
        "variable (G : Gencode)",
        "def Goal_claim : Prop := True\n\nvariable (G : Gencode)",
    )
    assert "def Goal_claim" in proof
    assert not check_lean(golden_text("a1", GENERATED), proof, LEAN_DIR).ok
