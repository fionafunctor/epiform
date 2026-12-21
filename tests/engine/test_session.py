"""Starting, recording in and ending a run."""

from pathlib import Path

import pytest

from epiform.engine import nodes, session
from epiform.engine.errors import NoActiveRunError


def test_a_run_starts_with_its_name_core_and_software(tmp_path: Path) -> None:
    started = session.begin("tx2gene-demo", "v1", "a1-good", tmp_path)
    assert started.run.iri == "urn:epiform:run:tx2gene-demo:a1-good"
    assert started.run.core == "urn:epiform:core:v1"
    assert started.run.status == "started"
    assert [s.name for s in started.run.software] == ["epiform", "polars"]
    assert session.current() == started
    assert session.end().run.status == "finished"


def test_nothing_is_recorded_without_a_run(tmp_path: Path) -> None:
    session.begin("s", "v1", "r", tmp_path)
    session.end()
    with pytest.raises(NoActiveRunError):
        session.current()
    with pytest.raises(NoActiveRunError):
        session.record_nodes(nodes.File("f", "00" * 32, 1))


def test_recording_keeps_order_and_ignores_repeats(tmp_path: Path) -> None:
    session.begin("s", "v1", "r", tmp_path)
    first, second = nodes.File("f", "00" * 32, 1), nodes.File("g", "11" * 32, 2)
    session.record_nodes(first, second)
    session.record_nodes(first)
    assert session.end().ledger.nodes == (first, second)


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
    session.end()
