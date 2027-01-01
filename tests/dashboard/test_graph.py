"""What the server says about a run's record and core as graphs (the dashboard's graph page).

The run folder holds a golden record; the core release is the one shipped with the library.
"""

import json
import shutil
from pathlib import Path

from epiform.dashboard import core_graph, record_graph, run_graph

GOLDEN = Path(__file__).resolve().parents[2] / "examples" / "tx2gene" / "golden"
RELEASE = Path(__file__).resolve().parents[2] / "python" / "epiform" / "kb" / "releases" / "v1.nq"


def lay_out(study: Path) -> list[dict[str, object]]:
    folder = study / "runs" / "a1-good"
    folder.mkdir(parents=True)
    shutil.copy(GOLDEN / "a1" / "run.jsonld", folder / "record.jsonld")
    nodes: list[dict[str, object]] = json.loads((folder / "record.jsonld").read_text(encoding="utf-8"))["@graph"]
    return nodes


def test_every_record_entry_is_a_node_and_nothing_else_is(tmp_path: Path) -> None:
    written = lay_out(tmp_path)
    drawn = run_graph(tmp_path, "a1-good")
    assert drawn is not None and drawn["run"] == "a1-good"
    record = json.loads(json.dumps(drawn["record"]))
    assert [n["id"] for n in record["nodes"]] == [e["@id"] for e in written]
    assert [n["kind"] for n in record["nodes"]] == [e["@type"] for e in written]
    ids = {n["id"] for n in record["nodes"]}
    # A link is a statement the record itself makes: the source entry holds the target's identifier under that name.
    by_id = {str(e["@id"]): e for e in written}
    assert record["links"] and all(by_id[link["source"]][link["label"]] == link["target"] for link in record["links"])
    assert all(link["target"] in ids for link in record["links"])
    # A statement shows either as a link or as a line of details, never both and never dropped.
    for node in record["nodes"]:
        entry = by_id[node["id"]]
        linked = {link["label"] for link in record["links"] + record["to_core"] if link["source"] == node["id"]}
        detailed = {name for name, _ in node["details"]}
        assert detailed | {name for name in linked if "." not in name} == set(entry) - {"@id", "@type"}


def test_the_record_names_core_entries_and_the_links_say_where(tmp_path: Path) -> None:
    lay_out(tmp_path)
    drawn = json.loads(json.dumps(run_graph(tmp_path, "a1-good")))
    core_ids = {n["id"] for n in drawn["core"]["nodes"]}
    found = {(link["label"], link["target"]) for link in drawn["record"]["to_core"]}
    assert found == {
        ("identifiedAs", "urn:epiform:core:v1:dataset:gencode-38-annotation-gtf"),
        ("params.set", "urn:epiform:core:v1:idset:gencode-38-transcript-ids"),
    }
    assert all(target in core_ids for _, target in found)


def test_core_entries_and_links_are_the_release_files_statements() -> None:
    text = RELEASE.read_text(encoding="utf-8")
    drawn = core_graph(text, "urn:epiform:core:v1")
    nodes, links = drawn["nodes"], drawn["links"]
    assert isinstance(nodes, list) and isinstance(links, list)
    subjects = {line.split(" ", 1)[0].strip("<>") for line in text.splitlines() if line.strip()}
    assert {n["id"] for n in nodes} == subjects
    # Every statement of the file is counted once: as a type, a link, or a line of details.
    typed = sum(1 for n in nodes if n["kind"] != "no type stated")
    assert typed + len(links) + sum(len(n["details"]) for n in nodes) == len([l for l in text.splitlines() if l.strip()])
    assert {"IdSet", "Dataset", "MeaningKind", "LeanAssumption"} <= {n["kind"] for n in nodes}


def test_a_record_that_names_no_shipped_release_still_draws(tmp_path: Path) -> None:
    written = lay_out(tmp_path)
    for entry in written:
        if entry["@type"] == "Run":
            entry["core"] = "urn:epiform:core:v999"
    path = tmp_path / "runs" / "a1-good" / "record.jsonld"
    whole = json.loads(path.read_text(encoding="utf-8"))
    whole["@graph"] = written
    path.write_text(json.dumps(whole), encoding="utf-8")
    drawn = run_graph(tmp_path, "a1-good")
    assert drawn is not None and drawn["core"] is None and drawn["by_name"] == []
    record = drawn["record"]
    assert isinstance(record, dict) and record["to_core"] == [] and len(record["nodes"]) == len(written)
    assert run_graph(tmp_path, "no-such-run") is None


def test_record_graph_alone_needs_no_core() -> None:
    record: dict[str, object] = {"@graph": [{"@id": "a", "@type": "Table", "generatedBy": "b"}, {"@id": "b", "@type": "Operation", "op": "join"}]}
    drawn = record_graph(record, frozenset())
    assert drawn["links"] == [{"source": "a", "target": "b", "label": "generatedBy"}]
    assert drawn["nodes"] == [
        {"id": "a", "kind": "Table", "label": "table", "details": []},
        {"id": "b", "kind": "Operation", "label": "join", "details": [["op", "join"]]},
    ]


def test_record_meanings_are_paired_with_core_kinds_by_name_and_kept_apart(tmp_path: Path) -> None:
    written = lay_out(tmp_path)
    drawn = json.loads(json.dumps(run_graph(tmp_path, "a1-good")))
    meanings = {str(e["@id"]): str(e["kind"]) for e in written if e["@type"] == "Meaning"}
    assert {(link["source"], link["target"]) for link in drawn["by_name"]} == {
        (iri, f"urn:epiform:core:v1:kind:{kind}") for iri, kind in meanings.items()
    }
    assert len(meanings) == 3
    # They are not mixed in with the links the files write, and the name still shows among the details.
    written_links = drawn["record"]["links"] + drawn["record"]["to_core"]
    assert not any(link["source"] in meanings and "kind" in link["label"] for link in written_links)
    assert all(["kind", meanings[n["id"]]] in n["details"] for n in drawn["record"]["nodes"] if n["id"] in meanings)
