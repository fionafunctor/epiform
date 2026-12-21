"""Starting a run and recording in it."""

from pathlib import Path

import pytest

from epiform.engine import nodes, session


def test_a_run_starts_with_its_name_core_and_software(tmp_path: Path) -> None:
    started = session.begin("tx2gene-demo", "v1", "a1-good", tmp_path)
    assert started.run.iri == "urn:epiform:run:tx2gene-demo:a1-good"
    assert started.run.core == "urn:epiform:core:v1"
    assert started.run.status == "started"
    assert [s.name for s in started.run.software] == ["epiform", "polars"]
    assert started.ledger.nodes == ()


def test_recording_gives_a_new_session_and_leaves_the_old_one(tmp_path: Path) -> None:
    started = session.begin("s", "v1", "r", tmp_path)
    first, second = nodes.File("f", "00" * 32, 1), nodes.File("g", "11" * 32, 2)
    later = session.record_nodes(started, first, second)
    assert session.record_nodes(later, first) == later
    assert later.ledger.nodes == (first, second)
    assert started.ledger.nodes == ()


def test_two_runs_do_not_share_a_record(tmp_path: Path) -> None:
    one = session.Recorder(session.begin("s", "v1", "one", tmp_path))
    two = session.Recorder(session.begin("s", "v1", "two", tmp_path))
    one.record(nodes.File("f", "00" * 32, 1))
    assert len(one.session.ledger.nodes) == 1
    assert two.session.ledger.nodes == ()


def test_a_given_name_with_a_record_is_refused(tmp_path: Path) -> None:
    record = session.record_path(tmp_path, "taken")
    record.parent.mkdir()
    record.write_text("{}")
    with pytest.raises(FileExistsError):
        session.begin("s", "v1", "taken", tmp_path)


def test_a_drawn_name_avoids_existing_records(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(session, "ADJECTIVES", ("amber",))
    monkeypatch.setattr(session, "NOUNS", ("badger", "otter"))
    record = session.record_path(tmp_path, "amber-badger")
    record.parent.mkdir()
    record.write_text("{}")
    assert session.begin("s", "v1", None, tmp_path).run.name == "amber-otter"
