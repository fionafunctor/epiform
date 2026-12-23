"""The generator, away from the golden files: what it refuses and what it leaves out."""

import json
from pathlib import Path

import pytest

from epiform.generate import GenerationError, generate_lean
from epiform.generate.lean import declaration_order, lean_identifier
from epiform.kb import core as kb_core

GOLDEN = Path(__file__).parents[2] / "examples" / "tx2gene" / "golden"


def record(case: str) -> str:
    return (GOLDEN / case / "run.jsonld").read_text(encoding="utf-8")


def without(text: str, kind: str) -> str:
    """Drop every node of one type from a record's text."""
    document = json.loads(text)
    document["@graph"] = [n for n in document["@graph"] if n["@type"] != kind]
    return json.dumps(document)


def test_one_variable_line_per_assumption_in_dependency_order() -> None:
    lines = [ln for ln in generate_lean(record("a1")).splitlines() if ln.startswith("variable")]
    assert lines == [
        "variable (G : Gencode)",
        "variable {Sample : Type}",
        "variable (W : RnaMolecules Sample (G.TxId 38))",
    ]


def test_a_record_with_no_claim_is_refused() -> None:
    with pytest.raises(GenerationError, match="0 claims"):
        generate_lean(without(record("a1"), "Claim"))


def test_checks_do_not_reach_the_lean_file() -> None:
    # Lean never sees data: a check's counts stay in the record.
    assert generate_lean(without(record("a3"), "Check")) == generate_lean(record("a3"))
    assert "152988" not in generate_lean(record("a3"))


def test_one_assumption_with_two_releases_is_refused() -> None:
    core = kb_core.read_core("v1")
    by_iri = {a.iri: a for a in core.assumptions}
    w = next(a.iri for a in core.assumptions if a.variable == "W")
    with pytest.raises(GenerationError, match="releases 19 and 38"):
        declaration_order(by_iri, frozenset({(w, 38), (w, 19)}))


def test_assumptions_core_defines() -> None:
    core = kb_core.read_core("v1")
    assert sorted(a.variable for a in core.assumptions) == ["G", "Sample", "W"]
    w = next(a for a in core.assumptions if a.variable == "W")
    assert w.binder == "(W : RnaMolecules Sample (G.TxId {release}))"
    assert len(w.depends_on) == 2


def test_study_name_becomes_a_lean_identifier() -> None:
    assert lean_identifier("tx2gene-demo") == "tx2gene_demo"
