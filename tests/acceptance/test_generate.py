"""Run record to generated Lean file (spec P12; interfaces sections 4 to 6)."""

import pytest

from epiform.generate import generate_lean

from .conftest import CASES, golden_text


@pytest.mark.parametrize("case", sorted(CASES))
def test_generated_file_is_byte_identical_to_golden(case: str) -> None:
    generated = generate_lean(golden_text(case, "run.jsonld"))
    assert generated == golden_text(case, "lean/Study_tx2gene_demo.lean")


def test_generation_is_deterministic() -> None:
    record = golden_text("a1", "run.jsonld")
    assert generate_lean(record) == generate_lean(record)


def test_generated_file_holds_no_proofs() -> None:
    generated = generate_lean(golden_text("a1", "run.jsonld"))
    for word in ("theorem", "lemma", ":= by", "sorry", "axiom"):
        assert word not in generated
