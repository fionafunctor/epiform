"""The dashboard's Python side: which files a run has, and the read-only server.

The study here is built from the golden files of two demo cases, laid out as
the stages lay them out, so no script and no Lean run is needed.
"""

import hashlib
import json
import shutil
import threading
import urllib.error
import urllib.request
from collections.abc import Iterator
from pathlib import Path

import pytest

from epiform.cli.commands import kept_path
from epiform.dashboard import read_stage_file, run_names, serve, stage_files, study_summary, verdict

GOLDEN = Path(__file__).resolve().parents[2] / "examples" / "tx2gene" / "golden"


def lay_out(study: Path, case: str, run: str, *, proof: bool, verified: bool = True) -> None:
    """Copy one golden case into a study directory as the stages would write it."""
    (study / "staging").mkdir(exist_ok=True)
    shutil.copy(GOLDEN / case / "run.jsonld", study / "staging" / f"{run}.jsonld")
    lean = study / "lean" / run
    lean.mkdir(parents=True)
    shutil.copy(GOLDEN / case / "lean" / "Study_tx2gene_demo.lean", lean)
    if proof:
        shutil.copy(GOLDEN / case / "lean" / "Study_tx2gene_demo_Proof.lean", lean)
    if verified:
        out = study / "certificates" / run
        out.mkdir(parents=True)
        shutil.copy(GOLDEN / case / "certificate.json", out)
        (out / "lean_output.txt").write_text("", encoding="utf-8")


@pytest.fixture
def study(tmp_path: Path) -> Path:
    lay_out(tmp_path, "a1", "a1-good", proof=True)
    lay_out(tmp_path, "a3", "a3-release-19", proof=False)
    return tmp_path


def test_runs_are_those_with_a_finished_record(study: Path, tmp_path: Path) -> None:
    assert run_names(study) == ("a1-good", "a3-release-19")
    assert run_names(tmp_path / "nowhere") == ()


def test_stage_files_come_in_stage_order_with_their_writers(study: Path) -> None:
    files = stage_files(study, "a1-good")
    assert [file.key for file in files] == [
        "script", "record", "generated", "proof", "lean_output", "certificate"]
    by_key = {file.key: file for file in files}
    assert by_key["record"].path == Path("staging/a1-good.jsonld") and by_key["record"].exists
    assert by_key["generated"].written_by == "epiform generate"
    assert by_key["proof"].written_by == "a person or a model"
    assert by_key["proof"].path == Path("lean/a1-good/Study_tx2gene_demo_Proof.lean")
    assert not by_key["script"].exists and "not kept" in by_key["script"].note


def test_the_proof_file_is_the_one_the_certificate_records(study: Path) -> None:
    # Moved elsewhere in the study, it is still found, by its checksum.
    kept = study / "proofs" / "a1.lean"
    kept.parent.mkdir()
    (study / "lean" / "a1-good" / "Study_tx2gene_demo_Proof.lean").rename(kept)
    proof = {file.key: file for file in stage_files(study, "a1-good")}["proof"]
    assert proof.path == Path("proofs/a1.lean") and proof.exists

    # Changed after the certificate was made, it is no longer that file.
    kept.write_text(kept.read_text(encoding="utf-8") + "\n-- edited\n", encoding="utf-8")
    proof = {file.key: file for file in stage_files(study, "a1-good")}["proof"]
    assert proof.path is None and not proof.exists and "no file in the study" in proof.note


def test_copies_kept_at_verification_are_shown_whatever_happens_to_the_files(study: Path) -> None:
    lean = study / "lean" / "a1-good"
    for name in ("Study_tx2gene_demo.lean", "Study_tx2gene_demo_Proof.lean"):
        text = (lean / name).read_text(encoding="utf-8")
        kept = kept_path(study, hashlib.sha256(text.encode("utf-8")).hexdigest())
        kept.parent.mkdir(parents=True, exist_ok=True)
        kept.write_text(text, encoding="utf-8")  # what `epiform verify` does
        (lean / name).write_text(text + "\n-- edited after verification\n", encoding="utf-8")

    by_key = {file.key: file for file in stage_files(study, "a1-good")}
    for key, case_file in (("generated", "Study_tx2gene_demo.lean"),
                           ("proof", "Study_tx2gene_demo_Proof.lean")):
        assert by_key[key].exists and by_key[key].note == "The copy kept when the run was verified."
        assert read_stage_file(study, "a1-good", key) == (
            GOLDEN / "a1" / "lean" / case_file).read_text(encoding="utf-8")


def test_a_failed_run_has_no_proof_file_and_says_so(study: Path) -> None:
    proof = {file.key: file for file in stage_files(study, "a3-release-19")}["proof"]
    assert not proof.exists and proof.note == "The certificate was made without a proof file."


def test_the_verdict_is_read_from_the_certificate(study: Path) -> None:
    assert verdict(study, "a1-good") == "certified"
    assert verdict(study, "a3-release-19") == "failed"


def test_a_run_at_an_earlier_stage_is_shown_as_far_as_it_got(tmp_path: Path) -> None:
    lay_out(tmp_path, "a2", "a2-mean", proof=False, verified=False)  # D-P5
    assert verdict(tmp_path, "a2-mean") is None
    by_key = {file.key: file for file in stage_files(tmp_path, "a2-mean")}
    assert by_key["generated"].exists
    assert not by_key["certificate"].exists
    assert by_key["certificate"].note == "This file has not been written yet."
    assert "has not been verified" in by_key["proof"].note


def test_files_are_read_as_they_are_and_only_known_ones(study: Path) -> None:
    golden = (GOLDEN / "a1" / "lean" / "Study_tx2gene_demo.lean").read_text(encoding="utf-8")
    assert read_stage_file(study, "a1-good", "generated") == golden
    assert read_stage_file(study, "a1-good", "script") is None
    assert read_stage_file(study, "a1-good", "../../secrets") is None
    assert read_stage_file(study, "no-such-run", "record") is None


@pytest.fixture
def address(study: Path, tmp_path: Path) -> Iterator[str]:
    server = serve(study, tmp_path / "no-page-built", 0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()
    server.server_close()


def get(url: str) -> tuple[int, str]:
    try:
        with urllib.request.urlopen(url) as answer:
            return answer.status, answer.read().decode("utf-8")
    except urllib.error.HTTPError as error:
        return error.code, error.read().decode("utf-8")


def test_the_server_gives_the_summary_and_the_files(study: Path, address: str) -> None:
    status, body = get(f"{address}/api/study")
    assert status == 200 and json.loads(body) == study_summary(study)
    runs = {run["name"]: run for run in json.loads(body)["runs"]}
    assert runs["a1-good"]["verdict"] == "certified"

    status, body = get(f"{address}/api/runs/a1-good/files/certificate")
    assert status == 200
    assert json.loads(body) == json.loads((GOLDEN / "a1" / "certificate.json").read_text("utf-8"))

    assert get(f"{address}/api/runs/a1-good/files/script")[0] == 404
    assert get(f"{address}/api/runs/nope/files/record")[0] == 404
    assert get(f"{address}/api/other")[0] == 404


def test_without_a_built_page_the_server_says_how_to_build_it(address: str) -> None:
    status, body = get(address)
    assert status == 200 and "npm run build" in body
