"""The stages of a study, as functions over a study directory.

Each function does one stage and leaves a file a person can open:

==========  =====================================  ==============================
stage       reads                                  writes
==========  =====================================  ==============================
fetch       core's list of trusted files           ``data/<file>``
(script)    ``data/``                              ``staging/<run>.jsonld``
integrate   ``staging/<run>.jsonld``               ``.epiform/store``
generate    ``staging/<run>.jsonld``               ``lean/<run>/Study_<id>.lean``
verify      the generated file and the proof file  ``certificates/<run>/``
show        ``certificates/<run>/``                (prints the report)
run         a script, then the stages above        everything above for that run
==========  =====================================  ==============================

The proof file, ``lean/<run>/Study_<id>_Proof.lean``, is written by a person
or a model and is never touched here. Running a script is plain Python and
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
    """

    verdict: str
    certificate: Path
    lean_output: Path
    proof: Path | None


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
        finished record in ``staging/``.
    """
    script = script if script.is_absolute() else study_dir / script
    if not script.is_file():
        raise StageError(f"no script at {script}")
    staging = study_dir / "staging"
    before = set(staging.glob("*.jsonld"))
    done = subprocess.run([sys.executable, str(script.resolve())], cwd=study_dir, check=False)
    if done.returncode != 0:
        raise StageError(
            f"{script} stopped with an error (shown above), so nothing was checked. "
            "If its run name already has a record, delete that record in staging/ first.")
    written = sorted(set(staging.glob("*.jsonld")) - before)
    if len(written) != 1:
        raise StageError(
            f"{script} left {len(written)} new finished records in staging/; expected one "
            "(does it call run.finish()?)")
    return written[0].stem


def lean_folder(study_dir: Path, name: str) -> Path:
    """Say where a run's Lean files are kept.

    Parameters
    ----------
    study_dir : Path
        The study directory.
    name : str
        The run's name, for example ``"a1-good"``.

    Returns
    -------
    Path
        ``<study_dir>/lean/<name>``: one folder per run, so two runs of one
        study do not overwrite each other's files.
    """
    return study_dir / "lean" / name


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
        The file written, ``lean/<name>/Study_<id>.lean``. An earlier
        generated file is overwritten; the proof file beside it is not
        touched.

    Raises
    ------
    StageError
        If the run has no finished record.
    epiform.generate.GenerationError
        If the record is one the generator refuses.
    """
    text = generate_lean(_record_text(study_dir, name))
    folder = lean_folder(study_dir, name)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{module_name(text)}.lean"
    path.write_text(text, encoding="utf-8")
    return path


def kept_path(study_dir: Path, sha256: str) -> Path:
    """Say where the kept copy of a file with a given checksum is.

    Parameters
    ----------
    study_dir : Path
        The study directory.
    sha256 : str
        The checksum of the file's text, as 64 hexadecimal digits; a
        certificate records one for the generated file and one for the proof
        file.

    Returns
    -------
    Path
        ``<study_dir>/.epiform/kept/<sha256>``. ``.epiform/`` holds files that
        are not meant to be read by the user directly.
    """
    return study_dir / ".epiform" / "kept" / sha256


def _keep(study_dir: Path, text: str) -> None:
    """Keep a copy of a checked file's text, named by its checksum.

    A later edit of the file then cannot change what a certificate's
    checksum points at. A copy already there is the same text and is left.
    """
    path = kept_path(study_dir, hashlib.sha256(text.encode("utf-8")).hexdigest())
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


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
        ``lean/a1-good/Study_tx2gene_demo_Proof.lean``; a relative path is
        taken from the study directory. Default: no proof file. No file is
        looked for: a proof is checked only when it is named here.

    Returns
    -------
    Verified
        The verdict, the proof file checked, and the files written under
        ``certificates/<name>/``: ``certificate.json`` and ``lean_output.txt``.
        A copy of each Lean file checked is also kept under
        ``.epiform/kept/``, named by the checksum the certificate records.

    Raises
    ------
    StageError
        If the run has no finished record or no generated file, or
        ``proof_file`` is given and does not exist.
    """
    record = _record_text(study_dir, name)
    folder = lean_folder(study_dir, name)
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
    for checked in (generated, proof):
        if checked is not None:
            _keep(study_dir, checked)
    certificate = build_certificate(record, generated, proof, outcome)
    out = study_dir / "certificates" / name
    out.mkdir(parents=True, exist_ok=True)
    (out / "lean_output.txt").write_text(outcome.output, encoding="utf-8")
    (out / "certificate.json").write_text(
        json.dumps(certificate, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    outputs = certificate["outputs"]
    assert isinstance(outputs, list)
    return Verified(
        str(outputs[0]["verdict"]), out / "certificate.json", out / "lean_output.txt", proof_path)
