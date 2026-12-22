"""A run's record file, kept in step with the run."""

import json
from pathlib import Path

import pytest

from epiform.engine import nodes, session
from epiform.engine.errors import RunFinishedError
from epiform.engine.record import to_jsonld
from epiform.engine.recorder import Recorder

FILE = nodes.File("quant.parquet", "ab" * 32, 12)


def graph(study_dir: Path, name: str) -> list[dict[str, object]]:
    document = json.loads(session.record_path(study_dir, name).read_text())
    assert document["@id"] == f"urn:epiform:run:s:{name}"
    found: list[dict[str, object]] = document["@graph"]
    return found


def test_the_record_exists_from_the_start_and_is_unfinished(tmp_path: Path) -> None:
    Recorder(session.begin("s", "v1", "r", tmp_path))
    (run,) = graph(tmp_path, "r")
    assert (run["@type"], run["status"]) == ("Run", "started")


def test_each_recorded_node_reaches_the_file(tmp_path: Path) -> None:
    recorder = Recorder(session.begin("s", "v1", "r", tmp_path))
    recorder.record(FILE)
    assert [node["@id"] for node in graph(tmp_path, "r")] == ["urn:epiform:run:s:r", FILE.iri]
    assert graph(tmp_path, "r")[1]["sizeBytes"] == 12


def test_a_finished_run_says_so_and_takes_nothing_more(tmp_path: Path) -> None:
    recorder = Recorder(session.begin("s", "v1", "r", tmp_path))
    recorder.finish()
    assert graph(tmp_path, "r")[0]["status"] == "finished"
    with pytest.raises(RunFinishedError):
        recorder.record(FILE)
    with pytest.raises(RunFinishedError):
        recorder.finish()
    assert len(graph(tmp_path, "r")) == 1


def test_a_name_is_taken_once_its_run_has_started(tmp_path: Path) -> None:
    Recorder(session.begin("s", "v1", "r", tmp_path))
    with pytest.raises(FileExistsError, match="r"):
        session.begin("s", "v1", "r", tmp_path)


def test_two_runs_have_two_records(tmp_path: Path) -> None:
    one = Recorder(session.begin("s", "v1", "one", tmp_path))
    Recorder(session.begin("s", "v1", "two", tmp_path))
    one.record(FILE)
    assert len(graph(tmp_path, "one")) == 2
    assert len(graph(tmp_path, "two")) == 1


def test_the_same_session_gives_the_same_text(tmp_path: Path) -> None:
    started = session.record_nodes(session.begin("s", "v1", "r", tmp_path), FILE)
    assert to_jsonld(started) == to_jsonld(started)
    assert str(tmp_path) not in to_jsonld(started)


def test_properties_a_node_lacks_are_left_out(tmp_path: Path) -> None:
    table = nodes.Table("cd" * 32, (nodes.Column("tpm", "Float64"),))
    check = nodes.Check("urn:epiform:op:cd", "P2", "right-key-unique-and-non-null", "pass", 0)
    recorder = Recorder(session.begin("s", "v1", "r", tmp_path))
    recorder.record(FILE, table, check)
    _, file, recorded_table, recorded_check = graph(tmp_path, "r")
    assert "identifiedAs" not in file
    assert "meaning" not in recorded_table
    assert "params" not in recorded_check
