"""Which files a run has, stage by stage, read from its run folder.

The run folder, ``runs/<run>/``, is the source of truth: it holds what each
stage wrote and a copy of each file a person or a model wrote, as it was
when a stage used it. Nothing here writes, and nothing here works out what a
stage would have produced: a file that is not there is reported as not there
(dashboard spec, property D-P1).
"""

import json
from dataclasses import dataclass
from pathlib import Path

from epiform.engine.session import record_path, run_folder


@dataclass(frozen=True)
class StageFile:
    """One file of a run, as the stage rail shows it.

    Attributes
    ----------
    key : str
        A short fixed name: ``"script"``, ``"record"``, ``"generated"``,
        ``"proof"``, ``"lean_output"`` or ``"certificate"``.
    title : str
        What the file is, for a reader, for example ``"Generated Lean file"``.
    written_by : str
        Who or what writes the file, for example ``"epiform generate"``.
    path : Path or None
        The file's path from the study directory, for example
        ``Path("runs/a1-good/record.jsonld")``; ``None`` when the file is not
        there.
    exists : bool
        Whether the file is there now.
    note : str
        One sentence on the file's state when it is missing or special;
        empty otherwise.
    """

    key: str
    title: str
    written_by: str
    path: Path | None
    exists: bool
    note: str


def run_names(study_dir: Path) -> tuple[str, ...]:
    """List the runs of a study that have a finished record.

    Parameters
    ----------
    study_dir : Path
        The study directory, for example ``Path("examples/tx2gene")``.

    Returns
    -------
    tuple of str
        The run names, sorted, for example ``("a1-good", "a2-mean")``;
        empty when the study has no finished record.
    """
    return tuple(sorted(path.parent.name for path in (study_dir / "runs").glob("*/record.jsonld")))


def _certificate(study_dir: Path, name: str) -> dict[str, object] | None:
    """Read a run's certificate, or ``None`` when it has none."""
    path = run_folder(study_dir, name) / "certificate.json"
    if not path.is_file():
        return None
    loaded: dict[str, object] = json.loads(path.read_text(encoding="utf-8"))
    return loaded


def verdict(study_dir: Path, name: str) -> str | None:
    """Read a run's verdict from its certificate.

    The verdict is read and never worked out here (dashboard spec, D-P2).

    Parameters
    ----------
    study_dir : Path
        The study directory.
    name : str
        The run's name, for example ``"a2-mean"``.

    Returns
    -------
    str or None
        The verdict of the certificate's first output, for example
        ``"contingent"``; ``None`` when the run has no certificate.
    """
    certificate = _certificate(study_dir, name)
    if certificate is None:
        return None
    outputs = certificate["outputs"]
    assert isinstance(outputs, list)
    return str(outputs[0]["verdict"])


def _lean_files(study_dir: Path, name: str) -> tuple[Path | None, Path | None]:
    """The run's generated Lean file and the copy of the proof checked, if there."""
    files = sorted(run_folder(study_dir, name).glob("Study_*.lean"))
    generated = [path for path in files if not path.name.endswith("_Proof.lean")]
    proofs = [path for path in files if path.name.endswith("_Proof.lean")]
    return (generated[0] if len(generated) == 1 else None,
            proofs[0] if len(proofs) == 1 else None)


def stage_files(study_dir: Path, name: str) -> tuple[StageFile, ...]:
    """List a run's files in the order the stages make them.

    Parameters
    ----------
    study_dir : Path
        The study directory.
    name : str
        The run's name, for example ``"a1-good"``.

    Returns
    -------
    tuple of StageFile
        Six entries, in order: the script, the run record, the generated
        Lean file, the proof file, Lean's output and the certificate.
        An entry whose file is missing has ``exists=False`` and a note.
    """
    def entry(key: str, title: str, written_by: str, path: Path | None, note: str) -> StageFile:
        exists = path is not None and path.is_file()
        return StageFile(key, title, written_by,
                         path.relative_to(study_dir) if path is not None and exists else None,
                         exists, note if note or exists else "This file has not been written yet.")

    folder = run_folder(study_dir, name)
    generated, proof = _lean_files(study_dir, name)
    if proof is not None:
        proof_note = "A copy of the proof file, as it was when the run was verified."
    elif _certificate(study_dir, name) is None:
        proof_note = "The run has not been verified, so no proof file has been checked."
    else:
        proof_note = "The run was verified without a proof file."
    script = folder / "script.py"
    return (
        entry("script", "Python script", "you", script,
              "A copy of the script, as it was when the run started." if script.is_file()
              else "No copy of the script was kept with this run."),
        entry("record", "Run record", "Epiform, while the script runs",
              record_path(study_dir, name), ""),
        entry("generated", "Generated Lean file", "epiform generate",
              generated or folder / "Study_<id>.lean", ""),
        entry("proof", "Proof file", "a person or a model",
              proof or folder / "Study_<id>_Proof.lean", proof_note),
        entry("lean_output", "Lean's output", "Lean, run by epiform verify",
              folder / "lean_output.txt", ""),
        entry("certificate", "Certificate", "epiform verify, from Lean's answer",
              folder / "certificate.json", ""),
    )


def read_stage_file(study_dir: Path, name: str, key: str) -> str | None:
    """Read one of a run's files as text, exactly as it is on disk.

    Parameters
    ----------
    study_dir : Path
        The study directory.
    name : str
        The run's name. It must be one of ``run_names(study_dir)``.
    key : str
        Which file, by its ``StageFile.key``, for example ``"generated"``.

    Returns
    -------
    str or None
        The file's text; ``None`` when the run or the key is unknown or the
        file is not there.
    """
    if name not in run_names(study_dir):
        return None
    for file in stage_files(study_dir, name):
        if file.key == key and file.exists and file.path is not None:
            return (study_dir / file.path).read_text(encoding="utf-8")
    return None
