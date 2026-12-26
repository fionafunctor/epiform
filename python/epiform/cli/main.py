"""The ``epiform`` command: one sub-command per stage of a study.

Run inside a study directory (or pass ``--study-dir``)::

    epiform fetch                 # trusted input files into data/
    python notebooks/a1_good.py   # the run; writes staging/a1-good.jsonld
    epiform integrate a1-good     # the record into the study's store
    epiform generate a1-good      # lean/a1-good/Study_<id>.lean
    epiform verify a1-good        # certificates/a1-good/certificate.json
"""

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from epiform.cli import commands
from epiform.engine.record import RecordError
from epiform.generate import GenerationError
from epiform.kb import store
from epiform.verify.lean import LeanSetupError


def parser() -> argparse.ArgumentParser:
    """Build the command's argument parser.

    Returns
    -------
    argparse.ArgumentParser
        A parser with the sub-commands ``fetch``, ``integrate``,
        ``generate`` and ``verify``.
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
        ("verify", "check the Lean files and write the certificate"),
    ):
        stage = stages.add_parser(name, help=text)
        stage.add_argument("run", help="the run's name, for example a1-good")
    stages.choices["verify"].add_argument(
        "--lean-dir", type=Path, default=None,
        help="the built Lean package (default: the nearest lean/ folder above the study)")
    return top


def main(arguments: Sequence[str] | None = None) -> int:
    """Run one stage and say what it wrote.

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
        if chosen.stage == "fetch":
            for fetched in commands.fetch(study, chosen.core):
                print(f"{'downloaded' if fetched.downloaded else 'already there'}: {fetched.path}")
        elif chosen.stage == "integrate":
            done = store.integrate(study, chosen.run)
            state = "already integrated" if done.already_there else "integrated"
            print(f"{state}: {done.run} ({done.statements} statements) into {done.study}")
        elif chosen.stage == "generate":
            print(f"wrote {commands.generate(study, chosen.run)}")
        else:
            lean_dir = chosen.lean_dir or commands.find_lean_package(study)
            verified = commands.verify(study, chosen.run, lean_dir)
            print(f"verdict: {verified.verdict}")
            print(f"wrote {verified.certificate}")
            print(f"wrote {verified.lean_output}")
    except (commands.StageError, store.IntegrationError, GenerationError, RecordError,
            LeanSetupError) as error:
        print(f"epiform {chosen.stage}: {error}", file=sys.stderr)
        return 1
    return 0
