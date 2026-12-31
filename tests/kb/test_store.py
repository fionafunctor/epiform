"""Integration of finished run records into the study's store."""

import shutil
from pathlib import Path

import pyoxigraph as pox
import pytest

from epiform.engine.record import RecordError
from epiform.kb.store import IntegrationError, accepted_runs, integrate, store_path

GOLDEN = Path(__file__).parents[2] / "examples" / "tx2gene" / "golden"
A1 = "urn:epiform:run:tx2gene-demo:a1-good"


def study_with(tmp_path: Path, *cases: tuple[str, str]) -> Path:
    """Make a study directory holding golden records as finished records."""
    for case, name in cases:
        (tmp_path / "runs" / name).mkdir(parents=True)
        shutil.copy(GOLDEN / case / "run.jsonld", tmp_path / "runs" / name / "record.jsonld")
    return tmp_path


def test_a_finished_run_is_integrated_and_accepted(tmp_path: Path) -> None:
    study = study_with(tmp_path, ("a1", "a1-good"))
    done = integrate(study, "a1-good")
    assert done.run == A1 and not done.already_there
    assert accepted_runs(study, "tx2gene-demo") == ((A1, done.record_sha256),)


def test_the_runs_graph_holds_exactly_the_records_statements(tmp_path: Path) -> None:
    study = study_with(tmp_path, ("a1", "a1-good"))
    done = integrate(study, "a1-good")
    text = (GOLDEN / "a1" / "run.jsonld").read_text(encoding="utf-8")
    expected = set(pox.parse(text, format=pox.RdfFormat.JSON_LD))
    store = pox.Store.read_only(str(store_path(study)))
    assert set(store.quads_for_pattern(None, None, None, pox.NamedNode(A1))) == expected
    assert done.statements == len(expected)


def test_core_and_each_run_keep_their_own_graphs(tmp_path: Path) -> None:
    study = study_with(tmp_path, ("a1", "a1-good"), ("a3", "a3-release-19"))
    integrate(study, "a1-good")
    integrate(study, "a3-release-19")
    store = pox.Store.read_only(str(store_path(study)))
    graphs = sorted(g.value for g in store.named_graphs() if isinstance(g, pox.NamedNode))
    assert graphs == [
        "urn:epiform:core:v1",
        A1,
        "urn:epiform:run:tx2gene-demo:a3-release-19",
        "urn:epiform:study:tx2gene-demo",
    ]
    assert len(accepted_runs(study, "tx2gene-demo")) == 2


def test_integrating_twice_changes_nothing(tmp_path: Path) -> None:
    study = study_with(tmp_path, ("a1", "a1-good"))
    first = integrate(study, "a1-good")
    again = integrate(study, "a1-good")
    assert again.already_there and again.statements == first.statements


def test_an_unfinished_run_is_never_integrated(tmp_path: Path) -> None:
    study = study_with(tmp_path)
    (study / "runs" / "a1-good").mkdir(parents=True)
    shutil.copy(GOLDEN / "a1" / "run.jsonld",
                study / "runs" / "a1-good" / "record.20261222T065526123456Z.jsonld.unfinished")
    with pytest.raises(IntegrationError, match="1 unfinished"):
        integrate(study, "a1-good")
    assert accepted_runs(study, "tx2gene-demo") == ()


def test_an_altered_record_is_refused(tmp_path: Path) -> None:
    study = study_with(tmp_path, ("a1", "a1-good"))
    path = study / "runs" / "a1-good" / "record.jsonld"
    text = path.read_text(encoding="utf-8")
    assert '"how": "left"' in text
    path.write_text(text.replace('"how": "left"', '"how": "inner"'), encoding="utf-8")
    with pytest.raises(RecordError):
        integrate(study, "a1-good")


def test_a_different_record_under_an_accepted_name_is_refused(tmp_path: Path) -> None:
    study = study_with(tmp_path, ("a1", "a1-good"))
    integrate(study, "a1-good")
    path = study / "runs" / "a1-good" / "record.jsonld"
    path.write_text(path.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    with pytest.raises(IntegrationError, match="different record"):
        integrate(study, "a1-good")
