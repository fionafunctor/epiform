"""From a golden record to its golden certificate, with Lean run for real.

The other certificate tests hand ``build_certificate`` an outcome written by
hand. Here the outcome is what Lean actually reports, so the two halves of
the verify step are checked together (spec done-condition; M7, M9).
"""

import json

import pytest

from epiform.generate import generate_lean
from epiform.verify import build_certificate, check_lean

from .conftest import CASES, GOLDEN, LEAN_DIR, golden_text


@pytest.mark.parametrize("case", sorted(CASES))
def test_record_to_certificate(case: str) -> None:
    record = golden_text(case, "run.jsonld")
    generated = generate_lean(record)
    path = GOLDEN / case / "lean" / "Study_tx2gene_demo_Proof.lean"
    proof = path.read_text(encoding="utf-8") if path.exists() else None
    outcome = check_lean(generated, proof, LEAN_DIR)
    certificate = build_certificate(record, generated, proof, outcome)
    assert certificate == json.loads(golden_text(case, "certificate.json"))


def test_a3_lean_output_is_the_saved_one() -> None:
    outcome = check_lean(golden_text("a3", "lean/Study_tx2gene_demo.lean"), None, LEAN_DIR)
    assert outcome.output == golden_text("a3", "lean_output.txt")
