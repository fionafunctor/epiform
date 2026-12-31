"""The stages of a study, as functions over a study directory.

Each function does one stage and leaves a file a person can open:

==========  ======================================  ===================================
stage       reads                                   writes, all under ``runs/<run>/``
==========  ======================================  ===================================
fetch       core's list of trusted files            ``data/<file>`` (not under a run)
(script)    ``data/``                               ``record.jsonld``, ``script.py``
integrate   ``record.jsonld``                       ``.epiform/store`` (not under a run)
generate    ``record.jsonld``                       ``Study_<id>.lean``
verify      the generated file; the proof file      ``Study_<id>_Proof.lean`` (a copy),
            named with ``--proof``                  ``lean_output.txt``, ``certificate.json``
show        ``certificate.json``                    (prints the report)
run         a script, then the stages above         everything above for that run
==========  ======================================  ===================================

Files written by a person or a model, the script and the proof file, have
their homes outside the run folders (``scripts/``, ``proofs/``). A stage that
uses one keeps a copy of it in the run folder, so the run folder shows what
was used. No stage writes or changes a proof. Running a script is plain Python and
has no function of its own.
"""

import hashlib
import json
import subprocess
import sys
import time
import urllib.request
from dataclasses import dataclass
from pathlib import Path

from epiform.engine import session
from epiform.generate import generate_lean
from epiform.kb import core as kb_core
from epiform.verify import build_certificate, check_lean
from epiform.verify.lean import module_name
from epiform.verify.meanings import build_meanings

ATTEMPTS = 8
WAIT_SECONDS = 20


class StageError(Exception):
    """A stage cannot run. The message says what is missing."""


@dataclass(frozen=True)
class Fetched:
    """One trusted file after ``fetch``.

    Attributes
    ----------
    path : Path
        Where the file is, for example
        ``data/gencode.v38.annotation.gtf.gz``.
    downloaded : bool
        False when the file was already there with the right checksum.
    """

    path: Path
    downloaded: bool


@dataclass(frozen=True)
class Verified:
    """What ``verify`` found and wrote.

    Attributes
    ----------
    verdict : str
        ``"certified"``, ``"contingent"``, ``"falsified"``,
        ``"undetermined"`` or ``"failed"``.
    certificate : Path
        The certificate file.
    lean_output : Path
        What Lean printed.
    proof : Path or None
        The proof file that was checked; ``None`` when there was none.
    meanings : Path
        What Lean derived for each table.
    """

    verdict: str
    certificate: Path
    lean_output: Path
    proof: Path | None
    meanings: Path


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for block in iter(lambda: file.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def fetch(study_dir: Path, core_release: str) -> tuple[Fetched, ...]:
    """Download the trusted files a core release knows, into ``data/``.

    A file already present with the published checksum is left alone. A
    downloaded file is kept only if its checksum matches.

    Parameters
    ----------
    study_dir : Path
        The study directory.
    core_release : str
        The core release, for example ``"v1"``.

    Returns
    -------
    tuple of Fetched
        One entry per trusted file, in core's order.

    Raises
    ------
    StageError
        If a download keeps failing, or a downloaded file does not have the
        published checksum.
    """
    data = study_dir / "data"
    data.mkdir(exist_ok=True)
    done: list[Fetched] = []
    for dataset in kb_core.read_core(core_release).datasets:
        target = data / dataset.file_name
        if target.exists() and _sha256(target) == dataset.sha256:
            done.append(Fetched(target, False))
            continue
        partial = target.with_name(target.name + ".part")
        for attempt in range(ATTEMPTS):
            try:
                urllib.request.urlretrieve(dataset.download_url, partial)  # noqa: S310
                break
            except OSError as error:
                if attempt == ATTEMPTS - 1:
                    raise StageError(f"could not download {dataset.download_url}: {error}") from error
                time.sleep(WAIT_SECONDS)
        if _sha256(partial) != dataset.sha256:
            partial.unlink()
            raise StageError(f"{dataset.file_name} does not have the published checksum")
        partial.replace(target)
        done.append(Fetched(target, True))
    return tuple(done)


def _record_text(study_dir: Path, name: str) -> str:
    path = session.record_path(study_dir, name)
    if not path.exists():
        raise StageError(f"run {name!r} has no finished record at {path}; run its script first")
    return path.read_text(encoding="utf-8")


def run_script(study_dir: Path, script: Path) -> str:
    """Run a script in the study folder and name the run it recorded.

    The script runs as its own Python process, as ``python scripts/x.py``
    would, with the study folder as its working folder. What it prints goes
    straight to the terminal.

    Parameters
    ----------
    study_dir : Path
        The study directory.
    script : Path
        The script, for example ``scripts/a1_good.py``; a relative path is
        taken from the study directory.

    Returns
    -------
    str
        The name of the run whose finished record the script wrote, for
        example ``"a1-good"``.

    Raises
    ------
    StageError
        If the script is missing, if it fails (for example because its run
        name already has a record), or if it did not leave exactly one new
        finished record under ``runs/``.
    """
    script = script if script.is_absolute() else study_dir / script
    if not script.is_file():
        raise StageError(f"no script at {script}")
    before = set((study_dir / "runs").glob("*/record.jsonld"))
    done = subprocess.run([sys.executable, str(script.resolve())], cwd=study_dir, check=False)
    if done.returncode != 0:
        raise StageError(
            f"{script} stopped with an error (shown above), so nothing was checked. "
            "If its run name already has a record, delete that run's folder in runs/ first.")
    written = sorted(set((study_dir / "runs").glob("*/record.jsonld")) - before)
    if len(written) != 1:
        raise StageError(
            f"{script} left {len(written)} new finished records in runs/; expected one "
            "(does it call run.finish()?)")
    return written[0].parent.name


def generate(study_dir: Path, name: str) -> Path:
    """Write a run's generated Lean file from its record.

    Parameters
    ----------
    study_dir : Path
        The study directory.
    name : str
        The run's name.

    Returns
    -------
    Path
        The file written, ``runs/<name>/Study_<id>.lean``. An earlier
        generated file is overwritten.

    Raises
    ------
    StageError
        If the run has no finished record.
    epiform.generate.GenerationError
        If the record is one the generator refuses.
    """
    text = generate_lean(_record_text(study_dir, name))
    folder = session.run_folder(study_dir, name)
    path = folder / f"{module_name(text)}.lean"
    path.write_text(text, encoding="utf-8")
    return path


def find_lean_package(start: Path) -> Path:
    """Find the Lean package to check against, looking upward from a folder.

    Parameters
    ----------
    start : Path
        Where to start, usually the study directory.

    Returns
    -------
    Path
        The first ``lean`` folder holding a ``lean-toolchain`` file in
        ``start`` or a folder above it.

    Raises
    ------
    StageError
        If there is none.
    """
    for folder in (start.resolve(), *start.resolve().parents):
        if (folder / "lean" / "lean-toolchain").exists():
            return folder / "lean"
    raise StageError("no Lean package found above the study directory; pass --lean-dir")


def verify(study_dir: Path, name: str, lean_dir: Path, proof_file: Path | None = None) -> Verified:
    """Check a run's Lean files and write its certificate.

    The proof file is never written here. It is written beforehand, by a
    person or a model, against the generated file; this step only checks it.

    Parameters
    ----------
    study_dir : Path
        The study directory.
    name : str
        The run's name.
    lean_dir : Path
        The Lean package to check against, already built.
    proof_file : Path, optional
        The proof file to check, for example
        ``proofs/a1-good.lean``; a relative path is
        taken from the study directory. Default: no proof file. No file is
        looked for: a proof is checked only when it is named here.

    Returns
    -------
    Verified
        The verdict, the proof file checked, and the files written under
        the run folder: ``certificate.json`` and ``lean_output.txt``. Beside
        them it writes ``meanings.json``, what Lean derived for each table. A copy
        of the proof file checked is kept there too, as
        ``Study_<id>_Proof.lean``; with no proof file, an earlier copy is
        removed, so the folder shows the latest verification.

    Raises
    ------
    StageError
        If the run has no finished record or no generated file, or
        ``proof_file`` is given and does not exist.
    """
    record = _record_text(study_dir, name)
    folder = session.run_folder(study_dir, name)
    generated_files = sorted(p for p in folder.glob("Study_*.lean")
                             if not p.name.endswith("_Proof.lean"))
    if len(generated_files) != 1:
        raise StageError(f"{folder} has no generated Lean file; run generate first")
    generated = generated_files[0].read_text(encoding="utf-8")
    if proof_file is None:
        proof_path = None
    else:
        proof_path = proof_file if proof_file.is_absolute() else study_dir / proof_file
        if not proof_path.is_file():
            raise StageError(f"no proof file at {proof_path}")
    proof = None if proof_path is None else proof_path.read_text(encoding="utf-8")

    outcome = check_lean(generated, proof, lean_dir)
    certificate = build_certificate(record, generated, proof, outcome)
    out = folder
    kept_proof = folder / f"{generated_files[0].stem}_Proof.lean"
    if proof is None:
        kept_proof.unlink(missing_ok=True)  # the folder shows the latest verification only
    else:
        kept_proof.write_text(proof, encoding="utf-8")
    (out / "lean_output.txt").write_text(outcome.output, encoding="utf-8")
    (out / "meanings.json").write_text(
        json.dumps(build_meanings(record, outcome), indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    (out / "certificate.json").write_text(
        json.dumps(certificate, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    outputs = certificate["outputs"]
    assert isinstance(outputs, list)
    return Verified(
        str(outputs[0]["verdict"]), out / "certificate.json", out / "lean_output.txt", proof_path,
        out / "meanings.json")
