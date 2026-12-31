"""Starting a run and recording in it."""

from pathlib import Path

import pytest

from epiform.engine import nodes, session

T0 = "20261222T065526000000Z"


def test_a_run_starts_with_its_name_core_and_software(tmp_path: Path) -> None:
    started = session.begin("tx2gene-demo", "v1", "a1-good", tmp_path, T0)
    assert started.run.iri == "urn:epiform:run:tx2gene-demo:a1-good"
    assert started.run.core == "urn:epiform:core:v1"
    assert started.run.status == "started"
    assert [s.name for s in started.run.software] == ["epiform", "polars"]
    assert started.ledger.nodes == ()


def test_recording_gives_a_new_session_and_leaves_the_old_one(tmp_path: Path) -> None:
    started = session.begin("s", "v1", "r", tmp_path, T0)
    first, second = nodes.File("f", "00" * 32, 1), nodes.File("g", "11" * 32, 2)
    later = session.record_nodes(started, first, second)
    assert session.record_nodes(later, first) == later
    assert later.ledger.nodes == (first, second)
    assert started.ledger.nodes == ()


def test_a_given_name_with_a_record_is_refused(tmp_path: Path) -> None:
    record = session.record_path(tmp_path, "taken")
    record.parent.mkdir(parents=True)
    record.write_text("{}")
    with pytest.raises(FileExistsError):
        session.begin("s", "v1", "taken", tmp_path, T0)


def test_a_drawn_name_avoids_existing_records_finished_or_not(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(session, "ADJECTIVES", ("amber",))
    monkeypatch.setattr(session, "NOUNS", ("badger", "heron", "otter"))
    finished = session.record_path(tmp_path, "amber-badger")
    finished.parent.mkdir(parents=True)
    finished.write_text("{}")
    unfinished = session.unfinished_path(tmp_path, "amber-heron", T0)
    unfinished.parent.mkdir(parents=True)
    unfinished.write_text("{}")
    assert session.begin("s", "v1", None, tmp_path, T0).run.name == "amber-otter"
