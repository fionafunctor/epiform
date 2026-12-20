"""The engine's IDs agree with every node of the approved golden records."""

import json
from pathlib import Path
from typing import Any

import pytest

from epiform.engine import ids, nodes

GOLDEN = Path(__file__).resolve().parents[2] / "examples" / "tx2gene" / "golden"
CASES = ("a1", "a2", "a3")


def graph(case: str) -> list[dict[str, Any]]:  # Any: nodes are raw JSON of several shapes
    text = (GOLDEN / case / "run.jsonld").read_text(encoding="utf-8")
    found: list[dict[str, Any]] = json.loads(text)["@graph"]
    return found


def of_type(case: str, kind: str) -> list[dict[str, Any]]:  # Any: as above
    found = [n for n in graph(case) if n["@type"] == kind]
    assert found
    return found


def test_canonical_text() -> None:
    assert ids.canonical({"b": [1, "é"], "a": {"d": None, "c": True}}) == (
        '{"a":{"c":true,"d":null},"b":[1,"é"]}')


def test_key_order_does_not_change_a_digest() -> None:
    assert ids.digest({"x": 1, "y": [2, 3]}) == ids.digest({"y": [2, 3], "x": 1})
    assert ids.digest({"y": [3, 2], "x": 1}) != ids.digest({"y": [2, 3], "x": 1})


@pytest.mark.parametrize("case", CASES)
def test_meaning_ids(case: str) -> None:
    for n in of_type(case, "Meaning"):
        meaning = nodes.Meaning(
            n["kind"], n["release"], tuple(n["roles"].items()), n.get("complete"))
        assert meaning.iri == n["@id"]


@pytest.mark.parametrize("case", CASES)
def test_operation_and_table_ids(case: str) -> None:
    tables = {n["generatedBy"]: n for n in of_type(case, "Table")}
    for n in of_type(case, "Operation"):
        inputs: tuple[tuple[str, str], ...]
        if "left" in n:
            inputs = (("left", n["left"]), ("right", n["right"]))
        elif n["op"].startswith("load_"):
            inputs = (("file", n["used"]),)
        else:
            inputs = (("table", n["used"]),)
        table = tables[n["@id"]]
        meaning = table.get("meaning") if n["op"].startswith("load_") else None
        operation = nodes.Operation(
            n["inRun"], n["op"], ids.canonical(n["params"]), inputs, meaning)
        assert operation.iri == n["@id"]
        assert nodes.Table(operation.hash, ()).iri == table["@id"]


def test_polars_tree_is_not_hashed() -> None:
    base = nodes.Operation("run", "group_by_agg", ids.canonical({"by": ["g"]}), (("table", "t"),))
    with_tree = nodes.Operation(
        "run", "group_by_agg", ids.canonical({"by": ["g"]}), (("table", "t"),),
        polars_expr=ids.canonical([{"Agg": {"Sum": {"Column": "x"}}}]))
    assert base.iri == with_tree.iri


@pytest.mark.parametrize("case", CASES)
def test_check_ids(case: str) -> None:
    for n in of_type(case, "Check"):
        check = nodes.Check(
            n["about"], n["property"], n["check"], n["result"], n["count"],
            ids.canonical(n.get("params", {})))
        assert check.iri == n["@id"]


@pytest.mark.parametrize("case", CASES)
def test_claim_file_and_run_ids(case: str) -> None:
    for n in of_type(case, "Claim"):
        assert nodes.Claim(n["inRun"], n["table"], n["meaning"]).iri == n["@id"]
    for n in of_type(case, "File"):
        assert nodes.File(n["fileName"], n["sha256"], n["sizeBytes"]).iri == n["@id"]
    for n in of_type(case, "Run"):
        software = tuple(nodes.Software(s["name"], s["version"]) for s in n["software"])
        assert nodes.Run(n["study"], n["runName"], n["core"], n["status"], software).iri == n["@id"]
        assert [s.iri for s in software] == [s["@id"] for s in n["software"]]
