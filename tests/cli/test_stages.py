"""The demo study, stage by stage, from its scripts to its certificates.

Each case starts from the script in ``examples/tx2gene/scripts`` and goes
through the ``epiform`` command. Nothing is taken from the golden files
except what the results are compared with (spec done-condition).
"""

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
    shutil.copytree(STUDY / "proofs", tmp_path / "proofs")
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
    folder = study / "runs" / run
    assert (folder / "script.py").read_text() == (study / "scripts" / script).read_text()
    generated = (folder / "Study_tx2gene_demo.lean").read_text(encoding="utf-8")
    assert generated == (GOLDEN / case / "lean" / "Study_tx2gene_demo.lean").read_text(encoding="utf-8")

    proof = Path("proofs") / f"{run}.lean"
    kept_proof = folder / "Study_tx2gene_demo_Proof.lean"
    if (study / proof).exists():
        # A proof is checked only when it is named: without one nothing is settled.
        assert epiform(study, "verify", run) == 0
        assert "verdict: undetermined" in capsys.readouterr().out
        assert not kept_proof.exists()
        assert epiform(study, "verify", run, "--proof", str(proof)) == 0
        assert kept_proof.read_text() == (study / proof).read_text()  # the copy the run keeps
    else:
        assert epiform(study, "verify", run) == 0
    report = capsys.readouterr().out
    assert f"verdict: {verdict}" in report

    # Beside the record: where each step was written in the script (dashboard spec, view 1).
    record = json.loads((folder / "record.jsonld").read_text(encoding="utf-8"))["@graph"]
    steps = {n["@id"] for n in record if n["@type"] in ("Operation", "Claim")}
    positions = json.loads((folder / "positions.json").read_text(encoding="utf-8"))
    assert set(positions["places"]) == steps
    lines = (folder / "script.py").read_text().splitlines()
    for node in record:
        if node["@type"] == "Operation" and node["op"] == "join":
            (place,) = positions["places"][node["@id"]]
            assert place["line"] == place["end_line"]  # the join alone, not the whole chain
            assert lines[place["line"] - 1][place["column"]:place["end_column"]].endswith(
                'join(tx2gene, left_on="tx_id", right_on="transcript_id", how="left")')

    # Beside the certificate: what Lean derived for each table, tidied by Lean.
    meanings = json.loads((folder / "meanings.json").read_text(encoding="utf-8"))
    by_name = {t["definition"]: t for t in meanings["tables"]}
    assert by_name["t_load_parquet"]["meaning"] == "W.txTPM"
    assert all("True ∧" not in t[part] and ").1" not in t[part]
               for t in meanings["tables"] for part in ("rows", "meaning"))
    if verdict == "failed":
        # The join is rejected: the two loads still show the releases that clash.
        assert meanings["failed_definition"] == "t_join" and meanings["claims"] == []
        assert list(by_name) == ["t_load_gtf", "t_load_parquet"]
        assert by_name["t_load_gtf"]["keys"] == "G.TxId 19"
        assert by_name["t_load_parquet"]["keys"] == "Sample × G.TxId 38"
    else:
        assert meanings["failed_definition"] is None
        assert len(meanings["tables"]) == 5
        (claimed,) = meanings["claims"]
        assert claimed["claimed"] == "fun p => Real.log (1 + ↑(W.geneTPM (G.geneOf 38) p))"
        assert by_name["t_join"]["as_derived"]["keys"] == by_name["t_join"]["keys"]

        # Each formula also comes as a tree for the page to draw in words (view 1, words).
        def nodes(tree: object) -> list[dict[str, object]]:
            if isinstance(tree, dict):
                return ([tree] if "kind" in tree else []) + [n for v in tree.values() for n in nodes(v)]
            return [n for v in tree for n in nodes(v)] if isinstance(tree, list) else []

        everything = nodes(meanings)
        # Only the two number types have no case; nothing else falls back to Lean's text.
        assert {n["lean"] for n in everything if n["kind"] == "lean"} <= {"ℚ", "ℝ"}
        phrases = {n["name"]: (n["phrase"], n["slots"]) for n in everything if n["kind"] == "named"}
        assert phrases["Epiform.RnaMolecules.txTPM"] == (
            "TPM of transcript {t} in sample {s}", "_ (s, t)")
        assert phrases["Epiform.Gencode.geneOf"][1] == "_ r t"
        # Two binders may share a name in Lean; the tree tells them apart by id.
        final = by_name["t_group" if case == "a4" else "t_with_columns"]["structure"]["meaning"]
        binders = [n for n in nodes(final) if n["kind"] in ("fun", "sum", "count", "exists")]
        assert len(binders) >= 2 and len({n["id"] for n in binders}) == len(binders)
        used = {n["id"] for n in nodes(final) if n["kind"] == "var"}
        assert {n["id"] for n in binders} <= used | {n["id"] for n in binders if n["kind"] == "count"}
        assert claimed["structure"]["kind"] == "fun"
        if verdict == "contingent":
            (condition,) = meanings["conditions"]
            certificate = json.loads((folder / "certificate.json").read_text(encoding="utf-8"))
            proved = certificate["outputs"][0]["characterization"]
            assert condition["theorem"] == proved["proof"]
            assert condition["lean"] == proved["condition"]["lean"]  # the same text, with its tree
            assert condition["structure"]["kind"] == "fun"
        else:
            assert meanings["conditions"] == []
    assert epiform(study, "show", run) == 0
    assert capsys.readouterr().out in report  # show prints the same report verify printed
    certificate = json.loads((folder / "certificate.json").read_text(encoding="utf-8"))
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
        proof = STUDY / "proofs" / f"{run}.lean"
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
    (study / "runs" / "a3-release-19").mkdir(parents=True)
    shutil.copy(GOLDEN / "a3" / "run.jsonld", study / "runs" / "a3-release-19" / "record.jsonld")
    assert main(["--study-dir", str(study), "generate", "a3-release-19"]) == 0
    code = main(["--study-dir", str(study), "verify", "a3-release-19", "--lean-dir", str(empty)])
    assert code == 1
    assert not (study / "runs" / "a3-release-19" / "certificate.json").exists()
    assert "nothing was checked" in capsys.readouterr().err


def test_one_command_runs_a_script_through_to_its_report(
        study: Path, capsys: pytest.CaptureFixture[str]) -> None:
    proof = "proofs/a2-mean.lean"
    assert epiform(study, "run", "scripts/a2_mean.py", "--proof", proof) == 0
    printed = capsys.readouterr().out
    assert "verdict: contingent" in printed  # the script's own line goes to the terminal, not here
    steps = [line for line in printed.splitlines() if line.startswith("[")]
    assert [line[:5] for line in steps] == ["[1/4]", "[2/4]", "[3/4]", "[4/4]"]
    assert "\n\n[2/4] integrate" in printed and "\n\n[4/4] verify" in printed
    assert printed.rstrip().splitlines()[-1].count("verdict: contingent") == 1  # the report ends it
    certificate = json.loads((study / "runs" / "a2-mean" / "certificate.json").read_text("utf-8"))
    assert certificate == json.loads((GOLDEN / "a2" / "certificate.json").read_text(encoding="utf-8"))

    # The run name is taken now: a second go stops at the script and checks nothing.
    assert epiform(study, "run", "scripts/a2_mean.py") == 1
    assert "nothing was checked" in capsys.readouterr().err
    # With the record deleted by hand the same script goes through again.
    shutil.rmtree(study / "runs" / "a2-mean")
    assert epiform(study, "run", "scripts/a2_mean.py") == 0
    assert "verdict: undetermined" in capsys.readouterr().out  # no proof named, none checked


def test_one_command_refuses_a_missing_script(study: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert epiform(study, "run", "scripts/nothing.py") == 1
    assert "no script at" in capsys.readouterr().err


def test_verify_checks_the_proof_file_it_is_given_and_says_it_was_not_generated(
        study: Path, capsys: pytest.CaptureFixture[str]) -> None:
    script = subprocess.run([sys.executable, "scripts/a1_good.py"], cwd=study, check=True,
                            capture_output=True, text=True)
    assert script.stdout.splitlines()[-3:] == [
        "kept a copy of the script as runs/a1-good/script.py",
        "wrote runs/a1-good/record.jsonld",
        "Next: `epiform generate a1-good` writes a Lean file from this record."]
    assert epiform(study, "integrate", "a1-good") == 0
    assert epiform(study, "generate", "a1-good") == 0
    printed = capsys.readouterr().out
    assert "no epiform command writes one" in printed
    assert "Before writing one, run `epiform verify a1-good`" in printed

    # A proof file left in the run folder by an earlier verification is not picked up.
    kept = study / "proofs" / "a1-good.lean"
    shutil.copy(kept, study / "runs" / "a1-good" / "Study_tx2gene_demo_Proof.lean")

    assert epiform(study, "verify", "a1-good") == 0
    printed = capsys.readouterr().out
    assert "proof file: none" in printed and "verdict: undetermined" in printed
    assert "A proof file has to be written to settle it" in printed.splitlines()[-1]

    assert epiform(study, "verify", "a1-good", "--proof", "proofs/a1-good.lean") == 0
    printed = capsys.readouterr().out
    assert f"proof file: {kept} (written beforehand; checked here, not generated)" in printed
    assert "verdict: certified" in printed
    assert "A proof file has to be written" not in printed
    certificate = json.loads((study / "runs" / "a1-good" / "certificate.json").read_text("utf-8"))
    assert certificate == json.loads((GOLDEN / "a1" / "certificate.json").read_text(encoding="utf-8"))

    assert epiform(study, "verify", "a1-good", "--proof", "proofs/missing.lean") == 1
    assert "no proof file at" in capsys.readouterr().err
