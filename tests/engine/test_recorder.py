"""A run's record file, kept in step with the run."""

import json
from pathlib import Path

import pytest

from epiform.engine import nodes, session
from epiform.engine.errors import RunFinishedError
from epiform.engine.record import to_jsonld
from epiform.engine.recorder import Recorder

FILE = nodes.File("quant.parquet", "ab" * 32, 12)


def graph(study_dir: Path, name: str, finished: bool = False) -> list[dict[str, object]]:
    path = session.record_path(study_dir, name)
    other = session.unfinished_path(study_dir, name)
    if not finished:
        path, other = other, path
    assert not other.exists()
    document = json.loads(path.read_text())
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
    assert graph(tmp_path, "r", finished=True)[0]["status"] == "finished"
    with pytest.raises(RunFinishedError):
        recorder.record(FILE)
    with pytest.raises(RunFinishedError):
        recorder.finish()
    assert len(graph(tmp_path, "r", finished=True)) == 1


def test_a_finished_record_is_never_replaced(tmp_path: Path) -> None:
    Recorder(session.begin("s", "v1", "r", tmp_path)).finish()
    with pytest.raises(FileExistsError, match="r"):
        session.begin("s", "v1", "r", tmp_path)
    with pytest.raises(FileExistsError, match="r"):
        session.begin("s", "v1", "r", tmp_path, overwrite_unfinished=True)


def test_an_unfinished_record_is_replaced_by_a_new_run_of_the_same_name(tmp_path: Path) -> None:
    Recorder(session.begin("s", "v1", "r", tmp_path)).record(FILE)
    assert len(graph(tmp_path, "r")) == 2
    again = Recorder(session.begin("s", "v1", "r", tmp_path))
    assert len(graph(tmp_path, "r")) == 1
    again.finish()
    assert len(graph(tmp_path, "r", finished=True)) == 1


def test_an_unfinished_record_can_be_protected(tmp_path: Path) -> None:
    Recorder(session.begin("s", "v1", "r", tmp_path)).record(FILE)
    with pytest.raises(FileExistsError, match="unfinished"):
        session.begin("s", "v1", "r", tmp_path, overwrite_unfinished=False)
    assert len(graph(tmp_path, "r")) == 2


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
