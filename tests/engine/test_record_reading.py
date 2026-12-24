"""Reading a run record back: the golden records, and records that were altered."""

import json
from pathlib import Path

import pytest

from epiform.engine import nodes
from epiform.engine.record import RecordError, from_jsonld

GOLDEN = Path(__file__).parents[2] / "examples" / "tx2gene" / "golden"


def golden(case: str) -> str:
    return (GOLDEN / case / "run.jsonld").read_text()


@pytest.mark.parametrize("case", ["a1", "a2", "a3"])
def test_a_golden_record_reads_back_with_every_identifier_matching(case: str) -> None:
    record = from_jsonld(golden(case))
    assert record.run.status == "finished"
    assert [type(n).__name__ for n in record.nodes].count("Claim") == 1
    assert len(record.nodes) == len(json.loads(golden(case))["@graph"]) - 1


def test_the_fields_outside_identifiers_are_read_too() -> None:
    record = from_jsonld(golden("a3"))
    failed = [n for n in record.nodes if isinstance(n, nodes.Check) and n.result == "fail"]
    assert [(n.check, n.count) for n in failed] == [("left-keys-found-in-right", 152988)]
    grouped = next(n for n in record.nodes
                   if isinstance(n, nodes.Operation) and n.op == "group_by_agg")
    assert grouped.polars_expr == '[{"Agg":{"Sum":{"Column":"tpm"}}}]'


def test_a_record_whose_content_was_edited_is_refused() -> None:
    edited = golden("a1").replace('"function": "sum"', '"function": "mean"')
    with pytest.raises(RecordError, match="urn:epiform:op:"):
        from_jsonld(edited)
    with pytest.raises(RecordError, match="urn:epiform:meaning:"):
        from_jsonld(golden("a1").replace('"release": 38', '"release": 19'))


def test_text_that_is_not_a_record_is_refused() -> None:
    with pytest.raises(RecordError):
        from_jsonld("{}")
    with pytest.raises(RecordError):
        from_jsonld('{"@graph": [{"@id": "x", "@type": "File"}]}')
