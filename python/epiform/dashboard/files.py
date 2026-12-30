"""Which files a run has, stage by stage, read from a study directory.

Nothing here writes, and nothing here works out what a stage would have
produced: a file that is not there is reported as not there (dashboard spec,
property D-P1).
"""

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

from epiform.cli.commands import kept_path, lean_folder
from epiform.engine.session import record_path


AS_VERIFIED = "The copy kept when the run was verified."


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
        ``Path("staging/a1-good.jsonld")``; ``None`` when no path is known.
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
    return tuple(sorted(path.stem for path in (study_dir / "staging").glob("*.jsonld")))


def _certificate(study_dir: Path, name: str) -> dict[str, object] | None:
    """Read a run's certificate, or ``None`` when it has none."""
    path = study_dir / "certificates" / name / "certificate.json"
    if not path.is_file():
        return None
    loaded: dict[str, object] = json.loads(path.read_text(encoding="utf-8"))
    return loaded


def _find(value: object, key: str) -> str | None:
    """Find the first text stored under ``key`` anywhere in parsed JSON."""
    if isinstance(value, dict):
        found = value.get(key)
        if isinstance(found, str):
            return found
        children: list[object] = list(value.values())
    elif isinstance(value, list):
        children = value
    else:
        return None
    for child in children:
        inner = _find(child, key)
        if inner is not None:
            return inner
    return None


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


def _generated(study_dir: Path, name: str) -> tuple[Path | None, str]:
    """The run's generated Lean file, and a note on it.

    Once the run is verified this is the copy kept at that moment, so the
    page shows what Lean was given even if the file has been written again.
    """
    certificate = _certificate(study_dir, name)
    wanted = None if certificate is None else _find(certificate, "generated_file_sha256")
    if wanted is not None and kept_path(study_dir, wanted).is_file():
        return kept_path(study_dir, wanted), AS_VERIFIED
    files = sorted(path for path in lean_folder(study_dir, name).glob("Study_*.lean")
                   if not path.name.endswith("_Proof.lean"))
    return (files[0] if len(files) == 1 else None), ""


def _proof(study_dir: Path, name: str) -> tuple[Path | None, str]:
    """The proof file the certificate was made from, and a note on it.

    The certificate records the proof file's checksum and not its path. The
    copy kept when the run was verified is used. For a run verified before
    copies were kept, a file with that checksum is looked for: in the run's
    Lean folder first, then in the rest of the study directory.
    """
    certificate = _certificate(study_dir, name)
    if certificate is None:
        return None, "The run has not been verified, so no proof file has been checked."
    wanted = _find(certificate, "proof_file_sha256")
    if wanted is None:
        return None, "The certificate was made without a proof file."
    if kept_path(study_dir, wanted).is_file():
        return kept_path(study_dir, wanted), AS_VERIFIED
    own = sorted(lean_folder(study_dir, name).glob("*.lean"))
    others = sorted(path for path in study_dir.rglob("*.lean") if path not in own)
    for path in (*own, *others):
        if hashlib.sha256(path.read_bytes()).hexdigest() == wanted:
            return path, "Found by the checksum the certificate records."
    return None, (f"The certificate records a proof file with checksum {wanted[:12]}…; "
                  "no file in the study directory has it now.")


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
                         None if path is None else path.relative_to(study_dir),
                         exists, note if note or exists else "This file has not been written yet.")

    generated, generated_note = _generated(study_dir, name)
    proof, proof_note = _proof(study_dir, name)
    certificates = study_dir / "certificates" / name
    return (
        entry("script", "Python script", "you", None,
              "The script is not kept with the run yet, so it cannot be shown."),
        entry("record", "Run record", "Epiform, while the script runs",
              record_path(study_dir, name), ""),
        entry("generated", "Generated Lean file", "epiform generate",
              generated or lean_folder(study_dir, name) / "Study_<id>.lean", generated_note),
        entry("proof", "Proof file", "a person or a model", proof, proof_note),
        entry("lean_output", "Lean's output", "Lean, run by epiform verify",
              certificates / "lean_output.txt", ""),
        entry("certificate", "Certificate", "epiform verify, from Lean's answer",
              certificates / "certificate.json", ""),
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
