"""A run's record file, kept in step with the run."""

import json
from pathlib import Path

import pytest

from epiform.engine import nodes, session
from epiform.engine.errors import RunFinishedError
from epiform.engine.record import to_jsonld
from epiform.engine.recorder import Recorder

FILE = nodes.File("quant.parquet", "ab" * 32, 12)
T0, T1 = "20261222T065526000000Z", "20261222T070000000000Z"


def read(path: Path) -> list[dict[str, object]]:
    found: list[dict[str, object]] = json.loads(path.read_text())["@graph"]
    return found


def graph(study_dir: Path, name: str, finished: bool = False) -> list[dict[str, object]]:
    """The one record of a run name, which must be in the expected state."""
    final = session.record_path(study_dir, name)
    unfinished = session.unfinished_records(study_dir, name)
    if finished:
        assert unfinished == ()
        return read(final)
    assert not final.exists()
    (path,) = unfinished
    return read(path)


def test_the_record_exists_from_the_start_and_is_unfinished(tmp_path: Path) -> None:
    Recorder(session.begin("s", "v1", "r", tmp_path, T0))
    (run,) = graph(tmp_path, "r")
    assert (run["@type"], run["status"]) == ("Run", "started")


def test_each_recorded_node_reaches_the_file(tmp_path: Path) -> None:
    recorder = Recorder(session.begin("s", "v1", "r", tmp_path, T0))
    recorder.record(FILE)
    assert [node["@id"] for node in graph(tmp_path, "r")] == ["urn:epiform:run:s:r", FILE.iri]
    assert graph(tmp_path, "r")[1]["sizeBytes"] == 12


def test_a_finished_run_says_so_and_takes_nothing_more(tmp_path: Path) -> None:
    recorder = Recorder(session.begin("s", "v1", "r", tmp_path, T0))
    recorder.finish()
    assert graph(tmp_path, "r", finished=True)[0]["status"] == "finished"
    with pytest.raises(RunFinishedError):
        recorder.record(FILE)
    with pytest.raises(RunFinishedError):
        recorder.finish()
    assert len(graph(tmp_path, "r", finished=True)) == 1


def test_a_finished_record_is_never_replaced(tmp_path: Path) -> None:
    Recorder(session.begin("s", "v1", "r", tmp_path, T0)).finish()
    before = session.record_path(tmp_path, "r").read_text()
    with pytest.raises(FileExistsError, match="r"):
        session.begin("s", "v1", "r", tmp_path, T1)
    assert session.record_path(tmp_path, "r").read_text() == before


def test_a_run_that_stopped_early_keeps_its_record_when_the_name_is_reused(
    tmp_path: Path,
) -> None:
    Recorder(session.begin("s", "v1", "r", tmp_path, T0)).record(FILE)
    again = Recorder(session.begin("s", "v1", "r", tmp_path, T1))
    first, second = session.unfinished_records(tmp_path, "r")
    assert (len(read(first)), len(read(second))) == (2, 1)
    again.finish()
    assert session.unfinished_records(tmp_path, "r") == (first,)
    assert len(read(first)) == 2
    assert read(session.record_path(tmp_path, "r"))[0]["status"] == "finished"


def test_no_draft_files_are_left_behind(tmp_path: Path) -> None:
    recorder = Recorder(session.begin("s", "v1", "r", tmp_path, T0))
    recorder.record(FILE)
    recorder.finish()
    assert [p.name for p in (tmp_path / "runs" / "r").iterdir()] == ["record.jsonld"]


def test_unfinished_records_of_another_name_are_not_listed(tmp_path: Path) -> None:
    Recorder(session.begin("s", "v1", "r", tmp_path, T0))
    Recorder(session.begin("s", "v1", "r.extra", tmp_path, T0))
    assert len(session.unfinished_records(tmp_path, "r")) == 1


def test_two_runs_have_two_records(tmp_path: Path) -> None:
    one = Recorder(session.begin("s", "v1", "one", tmp_path, T0))
    Recorder(session.begin("s", "v1", "two", tmp_path, T0))
    one.record(FILE)
    assert len(graph(tmp_path, "one")) == 2
    assert len(graph(tmp_path, "two")) == 1


def test_the_same_session_gives_the_same_text(tmp_path: Path) -> None:
    started = session.record_nodes(session.begin("s", "v1", "r", tmp_path, T0), FILE)
    assert to_jsonld(started) == to_jsonld(started)
    assert str(tmp_path) not in to_jsonld(started)


def test_properties_a_node_lacks_are_left_out(tmp_path: Path) -> None:
    table = nodes.Table("cd" * 32, (nodes.Column("tpm", "Float64"),))
    check = nodes.Check("urn:epiform:op:cd", "P2", "right-key-unique-and-non-null", "pass", 0)
    recorder = Recorder(session.begin("s", "v1", "r", tmp_path, T0))
    recorder.record(FILE, table, check)
    _, file, recorded_table, recorded_check = graph(tmp_path, "r")
    assert "identifiedAs" not in file
    assert "meaning" not in recorded_table
    assert "params" not in recorded_check
