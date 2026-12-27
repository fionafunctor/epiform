"""The terminal report says what the certificate says, and no more."""

import json
from pathlib import Path

import pytest

from epiform.verify.report import GREEN, RED, YELLOW, render

GOLDEN = Path(__file__).parents[2] / "examples" / "tx2gene" / "golden"


def certificate(case: str) -> dict[str, object]:
    found: dict[str, object] = json.loads((GOLDEN / case / "certificate.json").read_text("utf-8"))
    return found


@pytest.mark.parametrize("case,verdict", [("a1", "certified"), ("a2", "contingent"), ("a3", "failed")])
def test_the_last_line_states_the_verdict(case: str, verdict: str) -> None:
    last = render(certificate(case)).splitlines()[-1]
    assert f"verdict: {verdict}" in last


def test_a_certified_run_shows_its_proof_checks_and_assumptions() -> None:
    text = render(certificate("a1"), width=400)
    assert "PROVED  Study.tx2gene_demo.Goal_claim" in text
    assert "Epiform.RnaMolecules.groupSum_txTPM_eq_geneTPM" in text
    assert text.count("PASS") == 6 and "FAIL" not in text
    assert "user-declared" in text and "knowledge-base" in text and "inherent" in text


def test_a_contingent_run_shows_the_condition_as_lean_printed_it() -> None:
    text = render(certificate("a2"), width=400)
    assert "CONDITIONAL" in text and "PROVED " not in text
    assert "{t | G.geneOf 38 t = p.2}.ncard = 1 ∨ W.geneTPM (G.geneOf 38) p = 0" in text
    assert "Epiform.KnownWrong.log1p_mean_txTPM_eq_log1p_geneTPM_iff" in text


def test_a_failed_run_names_the_definition_both_types_and_the_failed_check() -> None:
    text = render(certificate("a3"), width=400)
    assert "REJECTED  Study.tx2gene_demo.t_join" in text
    assert "G.TxId 38" in text and "G.TxId 19" in text
    assert text.count("FAIL") == 1 and "152988" in text


def test_every_statement_of_the_certificate_is_in_the_report() -> None:
    for case in ("a1", "a2", "a3"):
        found = certificate(case)
        text = render(found, width=400)
        outputs = found["outputs"]
        assert isinstance(outputs, list)
        for section in ("checked_at_run_time", "assumed"):
            for entry in outputs[0][section]:
                assert entry["statement"] in text


def test_long_hashes_are_shortened_and_plain_text_has_no_escape_codes() -> None:
    text = render(certificate("a1"))
    assert "43bd4091" in text and "43bd40915f7ab86d" not in text
    assert "\x1b" not in text


def test_colour_marks_passes_green_failures_red_and_contingent_yellow() -> None:
    failed = render(certificate("a3"), color=True)
    assert f"{GREEN}PASS" in failed and f"{RED}FAIL" in failed and f"{RED}REJECTED" in failed
    assert f"{YELLOW}CONDITIONAL" in render(certificate("a2"), color=True)
    assert RED not in render(certificate("a1"), color=True)
