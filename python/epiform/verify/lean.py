"""Asking Lean about a study's generated file and proof file.

Lean is run in a scratch folder against the repository's Lean package. Three
steps: compile the generated file; compile the proof file against it; run a
small inspection program (``Inspect.lean.template``, beside this module) that
asks Lean what each theorem states and uses, and what it derived for each
table. Nothing is read from comments,
and nothing is written inside the Lean package.
"""

import json
import os
import re
import shutil
import subprocess
import tempfile
from importlib import resources
from pathlib import Path

from epiform.verify.outcome import (
    ClaimedMeaning,
    ConditionShape,
    LeanOutcome,
    Origin,
    ProvedStatement,
    RowsCovered,
    TableMeaning,
)

TIMEOUT_SECONDS = 900
FORBIDDEN_AXIOM = "sorryAx"


class LeanSetupError(Exception):
    """Lean could not be run at all. The message says why."""


def _tool(name: str) -> str:
    found = shutil.which(name) or shutil.which(name, path=str(Path.home() / ".elan" / "bin"))
    if found is None:
        raise LeanSetupError(f"{name} is not installed; see lean/lean-toolchain")
    return found


def _lean_command(lean_dir: Path) -> tuple[str, str]:
    """Find the Lean program and the library path of a Lean package."""
    lake = _tool("lake")
    environment = {**os.environ, "PATH": f"{Path(lake).parent}{os.pathsep}{os.environ['PATH']}"}

    def ask(*words: str) -> str:
        done = subprocess.run([lake, "env", *words], cwd=lean_dir, env=environment,
                              capture_output=True, text=True, timeout=TIMEOUT_SECONDS)
        if done.returncode != 0:
            raise LeanSetupError(f"lake failed in {lean_dir}: {done.stderr.strip()}")
        return done.stdout.strip()

    return ask("which", "lean"), ask("printenv", "LEAN_PATH")


def module_name(generated: str) -> str:
    """Read the module name of a generated file from its namespace line.

    Parameters
    ----------
    generated : str
        The text of a generated Lean file.

    Returns
    -------
    str
        For a file with ``namespace Study.tx2gene_demo``, the name
        ``"Study_tx2gene_demo"``: the file name the proof file imports.

    Raises
    ------
    ValueError
        If the text has no such line.
    """
    found = re.search(r"^namespace Study\.(\w+)$", generated, flags=re.MULTILINE)
    if found is None:
        raise ValueError("the generated file has no `namespace Study.<id>` line")
    return f"Study_{found.group(1)}"


def failed_definition(generated: str, output: str, file_name: str) -> str | None:
    """Name the definition in which Lean reported its first error.

    Parameters
    ----------
    generated : str
        The text of the generated Lean file.
    output : str
        What Lean printed, with lines such as
        ``Study_tx2gene_demo.lean:52:53: error: ...``.
    file_name : str
        The file's name as it appears in those lines.

    Returns
    -------
    str or None
        The name after the last ``def`` at or before the first error's line,
        for example ``"t_join"``; ``None`` when no error names a line or no
        definition comes before it.
    """
    found = re.search(rf"^{re.escape(file_name)}:(\d+):\d+: error", output, flags=re.MULTILINE)
    if found is None:
        return None
    before = generated.splitlines()[: int(found.group(1))]
    names = [m.group(1) for line in before if (m := re.match(r"def (\S+)", line))]
    return names[-1] if names else None


def before_definition(generated: str, name: str) -> str | None:
    """The part of a generated file that comes before one definition.

    Used when that definition does not compile: the tables before it still
    have meanings Lean can report.

    Parameters
    ----------
    generated : str
        The text of the generated Lean file.
    name : str
        The definition, for example ``"t_join"``.

    Returns
    -------
    str or None
        The file's text up to the comment that opens the definition, then
        the file's own closing lines (``end`` and ``end Study.<id>``), so
        that it compiles as a file; ``None`` when the definition or the
        closing lines are not found.

    Examples
    --------
    >>> text = chr(10).join(["namespace Study.s", "", "/-- a -/", "def t_a := 1", "",
    ...                      "/-- b -/", "def t_b := x", "", "end Study.s", ""])
    >>> print(before_definition(text, "t_b"))
    namespace Study.s
    <BLANKLINE>
    /-- a -/
    def t_a := 1
    <BLANKLINE>
    end Study.s
    <BLANKLINE>
    """
    lines = generated.splitlines()
    at = next((i for i, line in enumerate(lines) if re.match(rf"def {re.escape(name)}\b", line)),
              None)
    if at is None:
        return None
    start = at
    while start > 0 and not lines[start].startswith("/--"):
        start -= 1
    if not lines[start].startswith("/--"):
        return None
    closing = next((i for i in range(len(lines) - 1, at, -1) if lines[i] == "end"), None)
    if closing is None:
        closing = next((i for i in range(len(lines) - 1, at, -1)
                        if lines[i].startswith("end ")), None)
    if closing is None:
        return None
    return "\n".join([*lines[:start], *lines[closing:]]) + "\n"


def read_meanings(output: str) -> tuple[
    tuple[TableMeaning, ...], tuple[ClaimedMeaning, ...], tuple[ConditionShape, ...]
]:
    """Read the meanings the inspection program printed.

    Parameters
    ----------
    output : str
        Lean's output for the inspection file: lines that start with
        ``EPIFORM-MEANING``, ``EPIFORM-CLAIMED`` or ``EPIFORM-CONDITION``,
        each followed by JSON.

    Returns
    -------
    tuple
        The tables' meanings, the goals' claimed meanings and the
        conditions of characterization theorems, in the order printed.
    """
    def lines(marker: str) -> list[dict[str, object]]:
        return [json.loads(line[len(marker):]) for line in output.splitlines()
                if line.startswith(marker)]

    def derived(found: object) -> tuple[tuple[str, str], ...]:
        assert isinstance(found, dict)
        return tuple(sorted((str(k), str(v)) for k, v in found.items()))

    def packed(found: object) -> str:
        return json.dumps(found, ensure_ascii=False, sort_keys=True)

    tables = tuple(
        TableMeaning(str(m["definition"]), str(m["keys"]), str(m["values"]), str(m["rows"]),
                     str(m["meaning"]), derived(m["as_derived"]), packed(m["structure"]))
        for m in lines("EPIFORM-MEANING "))
    claimed = tuple(ClaimedMeaning(str(c["goal"]), str(c["claimed"]), str(c["as_written"]),
                                   packed(c["structure"]))
                    for c in lines("EPIFORM-CLAIMED "))
    conditions = tuple(ConditionShape(str(c["theorem"]), str(c["lean"]), packed(c["structure"]))
                       for c in lines("EPIFORM-CONDITION "))
    return tables, claimed, conditions


def import_failed(text: str, output: str, file_name: str) -> bool:
    """Tell whether Lean stopped at a file's import lines.

    An error there says nothing about the study: Lean could not find a
    library, usually because the Lean package was never built.

    Parameters
    ----------
    text : str
        The text of the Lean file.
    output : str
        What Lean printed for it.
    file_name : str
        The file's name as it appears in Lean's messages.

    Returns
    -------
    bool
        True when the first error is at or before the last ``import`` line.

    Examples
    --------
    >>> import_failed("import A\\n\\ndef x := 1", "F.lean:1:0: error: unknown module", "F.lean")
    True
    >>> import_failed("import A\\n\\ndef x := y", "F.lean:3:9: error: unknown y", "F.lean")
    False
    """
    found = re.search(rf"^{re.escape(file_name)}:(\d+):\d+: error", output, flags=re.MULTILINE)
    imports = [n for n, line in enumerate(text.splitlines(), start=1) if line.startswith("import ")]
    return found is not None and bool(imports) and int(found.group(1)) <= imports[-1]


def _statement(found: dict[str, object]) -> ProvedStatement:
    def names(key: str) -> tuple[str, ...]:
        value = found[key]
        assert isinstance(value, list)
        return tuple(sorted(str(v) for v in value))

    def optional(key: str) -> str | None:
        value = found[key]
        return None if value is None else str(value)

    listed = found.get("origins", [])
    assert isinstance(listed, list)
    origins = tuple(
        Origin(name=str(o["name"]), kind=str(o["kind"]),
               module=None if o["module"] is None else str(o["module"]), source=str(o["from"]))
        for o in listed)
    return ProvedStatement(
        name=str(found["name"]), shape=str(found["shape"]), goal=optional("goal"),
        condition=optional("condition"), meaning_theorems=names("meaning_theorems"),
        known_wrong_theorems=names("known_wrong_theorems"), axioms=names("axioms"),
        origins=origins)


def read_inspection(output: str) -> tuple[
    tuple[ProvedStatement, ...], tuple[RowsCovered, ...], tuple[str, ...]
]:
    """Read what the inspection program printed.

    Parameters
    ----------
    output : str
        Lean's output for the inspection file: lines that start with
        ``EPIFORM-INSPECT``, ``EPIFORM-ROWS`` or ``EPIFORM-AXIOMS``, each
        followed by JSON.

    Returns
    -------
    tuple
        The theorems of the proof file in file order, the rows covered per
        goal, and the names of axioms the proof file declares.
    """
    def lines(marker: str) -> list[dict[str, object]]:
        return [json.loads(line[len(marker):]) for line in output.splitlines()
                if line.startswith(marker)]

    theorems = sorted(lines("EPIFORM-INSPECT "), key=lambda t: int(str(t["line"] or 0)))
    rows = tuple(RowsCovered(str(r["goal"]), str(r["of"]), str(r["lean"]))
                 for r in sorted(lines("EPIFORM-ROWS "), key=lambda r: str(r["goal"])))
    declared = [str(a) for line in output.splitlines() if line.startswith("EPIFORM-AXIOMS ")
                for a in json.loads(line[len("EPIFORM-AXIOMS "):])]
    return tuple(_statement(t) for t in theorems), rows, tuple(declared)


def check_lean(generated: str, proof: str | None, lean_dir: Path) -> LeanOutcome:
    """Compile a generated file, and its proof file if there is one.

    Parameters
    ----------
    generated : str
        The text of the generated Lean file.
    proof : str or None
        The text of the proof file; ``None`` when there is none.
    lean_dir : Path
        The Lean package the files are checked against (the repository's
        ``lean/``), already built. Nothing is written inside it.

    Returns
    -------
    LeanOutcome
        What Lean said. ``ok`` is false when either file fails to compile
        (a proof file that restates a goal fails this way: the name is
        taken), when the proof file declares an axiom, or when a theorem in
        it rests on ``sorry``.

    Raises
    ------
    LeanSetupError
        If Lean is not installed, or the package cannot be used: for example
        it was never built, so the generated file's imports fail. No outcome
        is returned then, because Lean checked nothing.
    ValueError
        If ``generated`` has no ``namespace Study.<id>`` line.
    """
    module = module_name(generated)
    lean, library = _lean_command(lean_dir)

    with tempfile.TemporaryDirectory(prefix="epiform-lean-") as scratch:
        folder = Path(scratch)
        environment = {**os.environ, "LEAN_PATH": f"{library}{os.pathsep}{folder}"}

        def run(name: str, text: str, keep: bool) -> tuple[bool, str]:
            (folder / f"{name}.lean").write_text(text, encoding="utf-8")
            out = ["-o", f"{name}.olean"] if keep else []
            done = subprocess.run([lean, *out, f"{name}.lean"], cwd=folder, env=environment,
                                  capture_output=True, text=True, timeout=TIMEOUT_SECONDS)
            return done.returncode == 0, done.stdout + done.stderr

        compiled, output = run(module, generated, keep=True)
        if not compiled and import_failed(generated, output, f"{module}.lean"):
            raise LeanSetupError(
                f"Lean could not import the library, so nothing was checked. Build it first: "
                f"run `lake exe cache get` and `lake build` in {lean_dir}.\n{output}")
        template = resources.files("epiform.verify").joinpath(
            "Inspect.lean.template").read_text(encoding="utf-8")

        def inspect(imported: str, studied: str, proved: str | None) -> tuple[bool, str]:
            return run("EpiformInspect", template
                       .replace("{IMPORT}", imported).replace("{GENERATED}", studied)
                       .replace("{PROOF}", "none" if proved is None else f"(some `{proved})"),
                       keep=False)

        if not compiled:
            failed = failed_definition(generated, output, f"{module}.lean")
            # The tables before the failure still have meanings: ask about that part alone.
            part = None if failed is None else before_definition(generated, failed)
            meanings: tuple[TableMeaning, ...] = ()
            if part is not None:
                part_ok, _ = run("EpiformPart", part, keep=True)
                if part_ok:
                    asked, report = inspect("EpiformPart", "EpiformPart", None)
                    if asked:
                        meanings, _, _ = read_meanings(report)
            return LeanOutcome(False, output, (), failed, (), meanings)
        proof_module = f"{module}_Proof"
        if proof is not None:
            compiled, more = run(proof_module, proof, keep=True)
            output += more
            if not compiled:
                return LeanOutcome(False, output, (), None, ())
        inspected, report = inspect(proof_module if proof is not None else module, module,
                                    proof_module if proof is not None else None)
        if not inspected:
            raise LeanSetupError(f"the inspection program failed:\n{report}")

    statements, rows, declared = read_inspection(report)
    cheating = bool(declared) or any(FORBIDDEN_AXIOM in s.axioms for s in statements)
    meanings, claimed, conditions = read_meanings(report)
    return LeanOutcome(not cheating, output, statements, None, rows, meanings, claimed, conditions)
