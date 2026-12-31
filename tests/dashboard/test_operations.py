"""What the server says about a run's operations (dashboard spec, view 1).

The run folder here holds a golden record and small hand-written positions and
meanings files, so no script and no Lean run is needed.
"""

import json
import shutil
from pathlib import Path

from epiform.dashboard import run_operations as read_operations

GOLDEN = Path(__file__).resolve().parents[2] / "examples" / "tx2gene" / "golden"


def run_operations(study: Path, name: str):  # type: ignore[no-untyped-def]  # JSON, as the page gets it
    """What the server would send, after a trip through JSON."""
    return json.loads(json.dumps(read_operations(study, name)))


def lay_out(study: Path) -> tuple[Path, list[dict[str, str]]]:
    folder = study / "runs" / "a1-good"
    folder.mkdir(parents=True)
    shutil.copy(GOLDEN / "a1" / "run.jsonld", folder / "record.jsonld")
    nodes = json.loads((folder / "record.jsonld").read_text(encoding="utf-8"))["@graph"]
    return folder, nodes


def test_a_record_alone_gives_operations_with_empty_parts(tmp_path: Path) -> None:
    lay_out(tmp_path)
    described = run_operations(tmp_path, "a1-good")
    assert described is not None
    assert [o["op"] for o in described["operations"]] == [
        "load_gtf", "load_parquet", "join", "group_by_agg", "with_columns"]
    assert described["has_positions"] is False and described["has_meanings"] is False
    assert all(o["meaning"] is None and o["places"] == [] and o["failed"] is False
               for o in described["operations"])
    join = described["operations"][2]
    tables = [o["table"] for o in described["operations"]]
    assert join["inputs"] == [tables[1], tables[0]]  # left, then right, as recorded
    # A load names the file it read, as the certificate's `assumed` entries name it; other steps name none.
    loads = [o for o in described["operations"] if str(o["op"]).startswith("load")]
    assert all(str(o["file"]).startswith("urn:epiform:file:sha256:") for o in loads) and len(loads) == 2
    assert join["file"] is None
    # Each check carries its identifier, so a certificate line can be matched to the step that made it.
    ids = [i for o in described["operations"] for i in o["check_ids"]]
    assert ids and all(str(i).startswith("urn:epiform:check:") for i in ids) and len(set(ids)) == len(ids)
    assert all(len(o["check_ids"]) == len(o["checks"]) for o in described["operations"])
    assert described["claim"]["table"] == tables[-1]
    assert described["claim"]["declared"]["kind"] == "Log1pGeneQuant"
    assert described["claim"]["claimed"] is None
    checks = described["operations"][1]["checks"]
    assert {"check": "key-rows-unique", "property": "P20", "result": "pass", "count": 0} in checks


def test_positions_and_meanings_are_matched_by_identifier(tmp_path: Path) -> None:
    folder, nodes = lay_out(tmp_path)
    join = next(n for n in nodes if n["@type"] == "Operation" and n["op"] == "join")
    claim = next(n for n in nodes if n["@type"] == "Claim")
    table = next(n["@id"] for n in nodes if n.get("generatedBy") == join["@id"])
    place = {"line": 26, "column": 4, "end_line": 26, "end_column": 70}
    (folder / "positions.json").write_text(json.dumps(
        {"script": "script.py", "places": {join["@id"]: [place, place | {"line": 40}]}}))
    meaning = {"table": table, "definition": "t_join", "keys": "K", "values": "V",
               "rows": "fun x => True", "meaning": "fun k => m", "as_derived": {}}
    (folder / "meanings.json").write_text(json.dumps({
        "tables": [meaning], "failed_definition": "t_group", "failed_table": "urn:nothing",
        "claims": [{"claim": claim["@id"], "goal": "Goal_claim", "claimed": "fun p => c",
                    "as_written": "fun p => c"}]}))

    described = run_operations(tmp_path, "a1-good")
    assert described is not None
    found = next(o for o in described["operations"] if o["op"] == "join")
    assert found["places"] == [place, place | {"line": 40}]  # one operation, two places
    assert found["meaning"] == meaning
    assert [o["op"] for o in described["operations"] if o["meaning"] is not None] == ["join"]
    assert described["claim"]["claimed"] == "fun p => c"
    assert described["failed_definition"] == "t_group"


def test_the_failed_operation_is_the_one_the_meanings_file_names(tmp_path: Path) -> None:
    folder, nodes = lay_out(tmp_path)
    join = next(n for n in nodes if n["@type"] == "Operation" and n["op"] == "join")
    table = next(n["@id"] for n in nodes if n.get("generatedBy") == join["@id"])
    (folder / "meanings.json").write_text(json.dumps(
        {"tables": [], "claims": [], "failed_definition": "t_join", "failed_table": table}))
    described = run_operations(tmp_path, "a1-good")
    assert described is not None
    assert [o["op"] for o in described["operations"] if o["failed"]] == ["join"]


def test_an_unknown_run_is_refused(tmp_path: Path) -> None:
    lay_out(tmp_path)
    assert run_operations(tmp_path, "no-such-run") is None
    assert run_operations(tmp_path, "../a1-good") is None


def test_a_contingent_runs_condition_is_read_from_the_certificate(tmp_path: Path) -> None:
    folder = tmp_path / "runs" / "a2-mean"
    folder.mkdir(parents=True)
    shutil.copy(GOLDEN / "a2" / "run.jsonld", folder / "record.jsonld")
    assert run_operations(tmp_path, "a2-mean")["claim"]["condition"] is None  # no certificate yet
    shutil.copy(GOLDEN / "a2" / "certificate.json", folder)
    certificate = json.loads((folder / "certificate.json").read_text(encoding="utf-8"))
    expected = certificate["outputs"][0]["characterization"]["condition"]["lean"]
    assert run_operations(tmp_path, "a2-mean")["claim"]["condition"] == expected
    assert run_operations(tmp_path, "a2-mean")["claim"]["condition_structure"] is None  # no meanings file
    (folder / "meanings.json").write_text(json.dumps({"tables": [], "claims": [], "conditions": [
        {"theorem": "Some.other_theorem", "lean": "x", "structure": {"kind": "true", "lean": "x"}},
        {"theorem": certificate["outputs"][0]["characterization"]["proof"], "lean": expected,
         "structure": {"kind": "fun", "lean": expected}}]}))
    # The tree shown is the one for the theorem the certificate names, not any other.
    assert run_operations(tmp_path, "a2-mean")["claim"]["condition_structure"] == {
        "kind": "fun", "lean": expected}

    lay_out(tmp_path)  # a certified run has no condition
    shutil.copy(GOLDEN / "a1" / "certificate.json", tmp_path / "runs" / "a1-good")
    assert run_operations(tmp_path, "a1-good")["claim"]["condition"] is None
