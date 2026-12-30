"""The demo study, stage by stage, from its scripts to its certificates.

Each case starts from the script in ``examples/tx2gene/scripts`` and goes
through the ``epiform`` command. Nothing is taken from the golden files
except what the results are compared with (spec done-condition).
"""

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from epiform.cli import main
from epiform.cli.commands import fetch

REPO = Path(__file__).resolve().parents[2]
STUDY = REPO / "examples" / "tx2gene"
GOLDEN = STUDY / "golden"
CASES = {
    "a1": ("a1_good.py", "a1-good", "certified"),
    "a2": ("a2_mean.py", "a2-mean", "contingent"),
    "a3": ("a3_release_19.py", "a3-release-19", "failed"),
    "a4": ("a4_log1p.py", "a4-log1p", "contingent"),
}


@pytest.fixture
def study(tmp_path: Path) -> Path:
    """A fresh copy of the demo study: scripts and proof files, shared data."""
    shutil.copytree(STUDY / "scripts", tmp_path / "scripts")
    shutil.copytree(STUDY / "lean", tmp_path / "lean",
                    ignore=shutil.ignore_patterns("Study_tx2gene_demo.lean"))
    (tmp_path / "data").symlink_to(STUDY / "data")
    return tmp_path


def epiform(study: Path, *words: str) -> int:
    return main(["--study-dir", str(study), *words, "--lean-dir", str(REPO / "lean")]
                if words[0] in ("verify", "run") else ["--study-dir", str(study), *words])


@pytest.mark.parametrize("case", sorted(CASES))
def test_script_to_certificate(case: str, study: Path, capsys: pytest.CaptureFixture[str]) -> None:
    script, run, verdict = CASES[case]
    subprocess.run([sys.executable, f"scripts/{script}"], cwd=study, check=True)

    assert epiform(study, "integrate", run) == 0
    assert epiform(study, "generate", run) == 0
    generated = (study / "lean" / run / "Study_tx2gene_demo.lean").read_text(encoding="utf-8")
    assert generated == (GOLDEN / case / "lean" / "Study_tx2gene_demo.lean").read_text(encoding="utf-8")

    proof = Path("lean") / run / "Study_tx2gene_demo_Proof.lean"
    if (study / proof).exists():
        # A proof is checked only when it is named: without one nothing is settled.
        assert epiform(study, "verify", run) == 0
        assert "verdict: undetermined" in capsys.readouterr().out
        assert epiform(study, "verify", run, "--proof", str(proof)) == 0
    else:
        assert epiform(study, "verify", run) == 0
    report = capsys.readouterr().out
    assert f"verdict: {verdict}" in report
    assert epiform(study, "show", run) == 0
    assert capsys.readouterr().out in report  # show prints the same report verify printed
    certificate = json.loads((study / "certificates" / run / "certificate.json").read_text(encoding="utf-8"))
    assert certificate == json.loads((GOLDEN / case / "certificate.json").read_text(encoding="utf-8"))


def test_stages_out_of_order_say_what_is_missing(study: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert epiform(study, "generate", "a1-good") == 1
    assert "run its script first" in capsys.readouterr().err
    assert epiform(study, "verify", "a3-release-19") == 1
    assert epiform(study, "show", "a1-good") == 1
    assert "run verify first" in capsys.readouterr().err


def test_fetch_leaves_files_with_the_right_checksum_alone(study: Path) -> None:
    assert all(not f.downloaded for f in fetch(study, "v1"))


def test_the_studys_scripts_and_proofs_are_the_golden_ones() -> None:
    for case, (script, run, _) in CASES.items():
        assert (STUDY / "scripts" / script).read_text() == (GOLDEN / case / "notebook.py").read_text()
        proof = STUDY / "lean" / run / "Study_tx2gene_demo_Proof.lean"
        golden = GOLDEN / case / "lean" / "Study_tx2gene_demo_Proof.lean"
        assert proof.exists() == golden.exists()
        if golden.exists():
            assert proof.read_text() == golden.read_text()


def test_verify_writes_no_certificate_when_lean_cannot_run_the_check(
    study: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # Stands in for a Lean package that was never built: the same toolchain,
    # and no Epiform library for the generated file to import.
    empty = tmp_path / "unbuilt"
    empty.mkdir()
    shutil.copy(REPO / "lean" / "lean-toolchain", empty / "lean-toolchain")
    (empty / "lakefile.toml").write_text('name = "unbuilt"\n', encoding="utf-8")
    (study / "staging").mkdir()
    shutil.copy(GOLDEN / "a3" / "run.jsonld", study / "staging" / "a3-release-19.jsonld")
    assert main(["--study-dir", str(study), "generate", "a3-release-19"]) == 0
    code = main(["--study-dir", str(study), "verify", "a3-release-19", "--lean-dir", str(empty)])
    assert code == 1
    assert not (study / "certificates").exists()
    assert "nothing was checked" in capsys.readouterr().err


def test_one_command_runs_a_script_through_to_its_report(
        study: Path, capsys: pytest.CaptureFixture[str]) -> None:
    proof = "lean/a2-mean/Study_tx2gene_demo_Proof.lean"
    assert epiform(study, "run", "scripts/a2_mean.py", "--proof", proof) == 0
    printed = capsys.readouterr().out
    assert "verdict: contingent" in printed  # the script's own line goes to the terminal, not here
    steps = [line for line in printed.splitlines() if line.startswith("[")]
    assert [line[:5] for line in steps] == ["[1/4]", "[2/4]", "[3/4]", "[4/4]"]
    assert "\n\n[2/4] integrate" in printed and "\n\n[4/4] verify" in printed
    assert printed.rstrip().splitlines()[-1].count("verdict: contingent") == 1  # the report ends it
    certificate = json.loads((study / "certificates" / "a2-mean" / "certificate.json").read_text("utf-8"))
    assert certificate == json.loads((GOLDEN / "a2" / "certificate.json").read_text(encoding="utf-8"))

    # The run name is taken now: a second go stops at the script and checks nothing.
    assert epiform(study, "run", "scripts/a2_mean.py") == 1
    assert "nothing was checked" in capsys.readouterr().err
    # With the record deleted by hand the same script goes through again.
    (study / "staging" / "a2-mean.jsonld").unlink()
    assert epiform(study, "run", "scripts/a2_mean.py") == 0
    assert "verdict: undetermined" in capsys.readouterr().out  # no proof named, none checked


def test_one_command_refuses_a_missing_script(study: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert epiform(study, "run", "scripts/nothing.py") == 1
    assert "no script at" in capsys.readouterr().err


def test_verify_checks_the_proof_file_it_is_given_and_says_it_was_not_generated(
        study: Path, capsys: pytest.CaptureFixture[str]) -> None:
    script = subprocess.run([sys.executable, "scripts/a1_good.py"], cwd=study, check=True,
                            capture_output=True, text=True)
    assert script.stdout.splitlines()[-2:] == [
        "wrote staging/a1-good.jsonld",
        "Next: `epiform generate a1-good` writes a Lean file from this record."]
    assert epiform(study, "integrate", "a1-good") == 0
    assert epiform(study, "generate", "a1-good") == 0
    printed = capsys.readouterr().out
    assert "no epiform command writes one" in printed
    assert "Before writing one, run `epiform verify a1-good`" in printed

    # The proof file beside the generated file is not picked up on its own.
    assert (study / "lean" / "a1-good" / "Study_tx2gene_demo_Proof.lean").exists()
    kept = study / "proofs" / "a1.lean"
    kept.parent.mkdir()
    shutil.copy(study / "lean" / "a1-good" / "Study_tx2gene_demo_Proof.lean", kept)

    assert epiform(study, "verify", "a1-good") == 0
    printed = capsys.readouterr().out
    assert "proof file: none" in printed and "verdict: undetermined" in printed
    assert "A proof file has to be written to settle it" in printed.splitlines()[-1]

    assert epiform(study, "verify", "a1-good", "--proof", "proofs/a1.lean") == 0
    printed = capsys.readouterr().out
    assert f"proof file: {kept} (written beforehand; checked here, not generated)" in printed
    assert "verdict: certified" in printed
    assert "A proof file has to be written" not in printed
    # A copy of each file Lean was given is kept, named by its checksum.
    for checked in (kept, study / "lean" / "a1-good" / "Study_tx2gene_demo.lean"):
        digest = hashlib.sha256(checked.read_bytes()).hexdigest()
        assert (study / ".epiform" / "kept" / digest).read_bytes() == checked.read_bytes()
    certificate = json.loads((study / "certificates" / "a1-good" / "certificate.json").read_text("utf-8"))
    assert certificate == json.loads((GOLDEN / "a1" / "certificate.json").read_text(encoding="utf-8"))

    assert epiform(study, "verify", "a1-good", "--proof", "proofs/missing.lean") == 1
    assert "no proof file at" in capsys.readouterr().err
