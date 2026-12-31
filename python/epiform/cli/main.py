"""The ``epiform`` command: one sub-command per stage of a study.

Run inside a study directory (or pass ``--study-dir``)::

    epiform fetch                 # trusted input files into data/
    python scripts/a1_good.py   # the run; writes runs/a1-good/record.jsonld
    epiform integrate a1-good     # the record into the study's store
    epiform generate a1-good      # runs/a1-good/Study_<id>.lean
    #   here a person or a model writes the proof file against the generated file
    epiform verify a1-good --proof proofs/a1-good.lean
                                  # runs/a1-good/certificate.json, and a report
    epiform show a1-good          # the report again, from the saved certificate

Or the run and its three stages in one go::

    epiform run scripts/a1_good.py --proof proofs/a1-good.lean
"""

import argparse
import json
import os
import shutil
import sys
from collections.abc import Sequence
from pathlib import Path

from epiform import dashboard
from epiform.cli import commands
from epiform.engine import session
from epiform.engine.record import RecordError
from epiform.generate import GenerationError
from epiform.kb import store
from epiform.verify.lean import LeanSetupError
from epiform.verify.report import BOLD, RESET, render


def parser() -> argparse.ArgumentParser:
    """Build the command's argument parser.

    Returns
    -------
    argparse.ArgumentParser
        A parser with the sub-commands ``fetch``, ``integrate``,
        ``generate``, ``verify``, ``show``, ``run`` and ``dashboard``.
    """
    top = argparse.ArgumentParser(prog="epiform", description="Stages of an Epiform study.")
    top.add_argument("--study-dir", type=Path, default=Path.cwd(),
                     help="the study directory (default: the current directory)")
    stages = top.add_subparsers(dest="stage", required=True)
    fetch = stages.add_parser("fetch", help="download the trusted input files into data/")
    fetch.add_argument("--core", default="v1", help="the core release (default: v1)")
    for name, text in (
        ("integrate", "load a finished run record into the study's store"),
        ("generate", "write the run's generated Lean file"),
        ("verify", "check the Lean files, write the certificate and print a report"),
        ("show", "print the report of a saved certificate"),
    ):
        stage = stages.add_parser(name, help=text)
        stage.add_argument("run", help="the run's name, for example a1-good")
    whole = stages.add_parser(
        "run", help="run a script, then integrate, generate and verify the run it recorded")
    whole.add_argument("script", type=Path, help="the script, for example scripts/a1_good.py")
    for name in ("verify", "run"):
        stages.choices[name].add_argument(
            "--lean-dir", type=Path, default=None,
            help="the built Lean package (default: the nearest lean/ folder above the study)")
        stages.choices[name].add_argument(
            "--proof", type=Path, default=None,
            help="the proof file to check, written beforehand (default: none; "
                 "no proof file is looked for)")
    board = stages.add_parser(
        "dashboard", help="serve a read-only page showing the study's runs, on this machine only")
    board.add_argument("--port", type=int, default=8765, help="the port (default: 8765)")
    board.add_argument("--assets", type=Path, default=None,
                       help="the folder with the built page (default: the one inside the package)")
    top.add_argument("--no-color", action="store_true",
                     help="plain text, also when writing to a terminal")
    return top


def _report(certificate_path: Path, plain: bool) -> str:
    """Render a saved certificate for the terminal this process writes to."""
    color = sys.stdout.isatty() and not plain and "NO_COLOR" not in os.environ
    certificate = json.loads(certificate_path.read_text(encoding="utf-8"))
    return render(certificate, color=color, width=min(shutil.get_terminal_size().columns, 110))


def _step(number: int, text: str, plain: bool) -> str:
    """Write the line ``run`` prints before each of its four steps."""
    line = f"[{number}/4] {text}"
    color = sys.stdout.isatty() and not plain and "NO_COLOR" not in os.environ
    return f"{BOLD}{line}{RESET}" if color else line


def main(arguments: Sequence[str] | None = None) -> int:
    """Run one stage (or, for ``run``, a script and its stages) and say what it wrote.

    Parameters
    ----------
    arguments : sequence of str, optional
        The command line without the program name, for example
        ``["generate", "a1-good"]``. Default: the process's own arguments.

    Returns
    -------
    int
        0 when the stage ran (whatever the verdict), 1 when it could not
        run; the reason is printed.
    """
    chosen = parser().parse_args(arguments)
    study: Path = chosen.study_dir
    try:
        if chosen.stage == "run":
            print(_step(1, f"run the script {chosen.script}", chosen.no_color), flush=True)
            name = commands.run_script(study, chosen.script)
            shared = ["--study-dir", str(study)] + (["--no-color"] if chosen.no_color else [])
            lean = (["--lean-dir", str(chosen.lean_dir)] if chosen.lean_dir else []) + (
                ["--proof", str(chosen.proof)] if chosen.proof else [])
            for number, text, words in (
                (2, "integrate: load the run's record into the study's store", ["integrate", name]),
                (3, "generate: write the Lean file from the record", ["generate", name]),
                (4, "verify: check the generated file and the proof file, write the certificate",
                 ["verify", name, *lean]),
            ):
                print("\n" + _step(number, text, chosen.no_color), flush=True)
                if main([*shared, *words]) != 0:
                    return 1
        elif chosen.stage == "fetch":
            for fetched in commands.fetch(study, chosen.core):
                print(f"{'downloaded' if fetched.downloaded else 'already there'}: {fetched.path}")
        elif chosen.stage == "integrate":
            done = store.integrate(study, chosen.run)
            state = "already integrated" if done.already_there else "integrated"
            print(f"{state}: {done.run} ({done.statements} statements) into {done.study}")
        elif chosen.stage == "generate":
            print(f"wrote {commands.generate(study, chosen.run)}")
            print("That file states the goals and holds no proofs. A proof file is written "
                  "against it by a person or a model; no epiform command writes one.")
            print(f"Before writing one, run `epiform verify {chosen.run}`: it reports at once "
                  "whether Lean rejects the generated file, in which case no proof file can help.")
        elif chosen.stage == "dashboard":
            assets = chosen.assets or Path(dashboard.__file__).parent / "static"
            server = dashboard.serve(study, assets, chosen.port)
            print(f"showing {study.resolve()} at http://127.0.0.1:{server.server_address[1]}")
            print("Read-only. Press Ctrl-C to stop.", flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                print()
            finally:
                server.server_close()
        elif chosen.stage == "show":
            path = session.run_folder(study, chosen.run) / "certificate.json"
            if not path.exists():
                raise commands.StageError(f"run {chosen.run!r} has no certificate; run verify first")
            print(_report(path, chosen.no_color), end="")
        else:
            lean_dir = chosen.lean_dir or commands.find_lean_package(study)
            verified = commands.verify(study, chosen.run, lean_dir, chosen.proof)
            if verified.proof is None:
                print("proof file: none, so nothing can be proved about the claim")
            else:
                print(f"proof file: {verified.proof} (written beforehand; checked here, "
                      "not generated)")
            print(f"wrote {verified.certificate}")
            print(f"wrote {verified.lean_output}")
            print(f"wrote {verified.meanings}")
            print()
            print(_report(verified.certificate, chosen.no_color), end="")
            if verified.verdict == "undetermined":
                print("\nLean accepts the generated file, and the claim is neither proved nor "
                      "rejected. A proof file has to be written to settle it: write one against "
                      f"the generated file, then run `epiform verify {chosen.run} --proof <file>`.")
    except (commands.StageError, store.IntegrationError, GenerationError, RecordError,
            LeanSetupError) as error:
        print(f"epiform {chosen.stage}: {error}", file=sys.stderr)
        return 1
    return 0
