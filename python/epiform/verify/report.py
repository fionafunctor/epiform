"""A certificate as text for a terminal.

The report says nothing the certificate does not: it is the same information
laid out to be read, with what passed in green and what failed in red. Long
identifiers are shortened; the certificate file keeps them whole.
"""

import textwrap
from collections.abc import Mapping

GREEN, RED, YELLOW, BOLD, DIM, RESET = (
    "\x1b[32m", "\x1b[31m", "\x1b[33m", "\x1b[1m", "\x1b[2m", "\x1b[0m")
VERDICT_COLORS = {
    "certified": GREEN, "contingent": YELLOW, "undetermined": YELLOW,
    "falsified": RED, "failed": RED,
}
VERDICT_WORDS = {
    "certified": "Lean proved that the output has the claimed meaning.",
    "contingent": "The output has the claimed meaning only where a condition holds.",
    "falsified": "Lean proved that the output does not have the claimed meaning.",
    "undetermined": "Nothing was proved about the claim.",
    "failed": "Lean rejected the generated file, so the pipeline's meaning does not type-check.",
}

JOINED = "\u00a0"  # a space that line wrapping does not break at

Entry = Mapping[str, object]


def _text(entry: Entry, key: str) -> str:
    value = entry.get(key)
    return "" if value is None else str(value)


def _entry(entry: Entry, key: str) -> Entry:
    value = entry.get(key)
    return value if isinstance(value, dict) else {}


def _entries(entry: Entry, key: str) -> list[Entry]:
    value = entry.get(key)
    return [v for v in value if isinstance(v, dict)] if isinstance(value, list) else []


def _names(entry: Entry, key: str) -> list[str]:
    value = entry.get(key)
    return [str(v) for v in value] if isinstance(value, list) else []


def short(identifier: str) -> str:
    """Shorten an identifier that ends in a long hash.

    Parameters
    ----------
    identifier : str
        For example ``"urn:epiform:table:d9745a07d1dc...99ad"`` (64 hex
        digits at the end).

    Returns
    -------
    str
        The last part with the hash cut to 8 digits, for example
        ``"table:d9745a07"``. Other text is returned unchanged.

    Examples
    --------
    >>> short("urn:epiform:table:" + "ab" * 32)
    'table:abababab'
    >>> short("urn:epiform:run:tx2gene-demo:a1-good")
    'urn:epiform:run:tx2gene-demo:a1-good'
    """
    head, _, tail = identifier.rpartition(":")
    if len(tail) == 64 and all(c in "0123456789abcdef" for c in tail):
        return f"{head.replace('sha256', '').rstrip(':').rpartition(':')[2]}:{tail[:8]}"
    return identifier


def render(certificate: Entry, color: bool = False, width: int = 100) -> str:
    """Lay a certificate out as text for a terminal.

    Parameters
    ----------
    certificate : mapping
        A certificate as ``build_certificate`` returns it, or as read back
        from ``certificate.json``.
    color : bool, optional
        Whether to colour the text with terminal escape codes: green for
        what passed, red for what failed, yellow for a contingent or
        undetermined verdict. Default: plain text.
    width : int, optional
        The line width to wrap at. Default 100.

    Returns
    -------
    str
        The report, ending in a line that states the verdict, for example
        ``===== a1-good  verdict: certified =====``.
    """
    def paint(text: str, *codes: str) -> str:
        return f"{''.join(codes)}{text}{RESET}" if color and codes else text

    def wrapped(text: str, first: str, rest: str) -> list[str]:
        found = textwrap.wrap(text, width=width, initial_indent=first, subsequent_indent=rest,
                              break_long_words=False, break_on_hyphens=False) or [first.rstrip()]
        return [line.replace(JOINED, " ") for line in found]

    def tag(text: str) -> str:
        """Write a bracketed note that stays on one line when the text wraps."""
        return f"  [{text}]".replace(" ", JOINED)

    def heading(text: str) -> list[str]:
        return ["", paint(text, BOLD)]

    def field(label: str, value: str) -> list[str]:
        return wrapped(value, f"      {label:<9} ", " " * 16)

    run_name = _text(certificate, "run").rpartition(":")[2]
    core = _text(certificate, "core").rpartition(":")[2]
    lines = [paint(f"{run_name}", BOLD) + f"   study {_text(certificate, 'study')}, core {core}"]
    verdicts: list[str] = []

    for output in _entries(certificate, "outputs"):
        verdict = _text(output, "verdict")
        verdicts.append(verdict)
        meaning = _entry(output, "meaning")
        roles = ", ".join(f"{role}={column}" for role, column in _entry(meaning, "roles").items())
        lines += heading("CLAIM")
        lines += wrapped(
            f"{short(_text(output, 'table'))} is {_text(meaning, 'kind')}, "
            f"release {_text(meaning, 'release')} ({roles})", "  ", "    ")

        lines += heading("WHAT LEAN SAID")
        proved = _entries(output, "proved")
        for entry in proved:
            lines.append(f"  {paint('PROVED', GREEN)}  {_text(entry, 'goal')}")
            lines += field("proof", _text(entry, "proof"))
            lines += field("uses", ", ".join(_names(entry, "meaning_theorems")) or "no labelled theorem")
            lines += field("axioms", ", ".join(_names(entry, "axioms")) or "none")
        characterization = _entry(output, "characterization")
        if characterization:
            lines.append(f"  {paint('CONDITIONAL', YELLOW)}  {_text(characterization, 'goal')}")
            lines += wrapped(_text(characterization, "statement"), "      ", "      ")
            lines += field("condition", _text(_entry(characterization, "condition"), "lean"))
            lines += field("proof", _text(characterization, "proof"))
            lines += field("uses", ", ".join(_names(characterization, "known_wrong_theorems"))
                           or "no labelled theorem")
            lines += field("axioms", ", ".join(_names(characterization, "axioms")) or "none")
        failure = _entry(output, "failure")
        if failure:
            where = _text(failure, "at_definition") or "the generated file"
            lines.append(f"  {paint('REJECTED', RED)}  {where}"
                         + (f"  ({short(_text(failure, 'at_table'))})" if failure.get("at_table") else ""))
            lines += field("reason", _text(failure, "reason"))
            for side in ("left", "right"):
                found = _entry(failure, side)
                if found:
                    lines += field(side, f"{_text(found, 'column')} : {_text(found, 'lean_type')}"
                                         f"  (release {_text(found, 'release')})")
            lines += field("details", _text(failure, "lean_output"))
        if not proved and not characterization and not failure:
            lines.append("  nothing")

        rows = _entry(output, "rows_covered")
        if rows:
            lines += heading("ROWS COVERED")
            lines += wrapped(_text(rows, "lean"), "  ", "    ")

        lines += heading("CHECKED ON THE DATA AT RUN TIME")
        for check in _entries(output, "checked_at_run_time"):
            passed = _text(check, "result") == "pass"
            mark = paint("PASS", GREEN) if passed else paint("FAIL", RED)
            note = tag(f"licenses {_text(check, 'licenses')}" if check.get("licenses")
                       else "not used in the proof")
            lines += wrapped(f"{_text(check, 'statement')}{note}",
                             f"  {mark}  {_text(check, 'property'):<4} ", " " * 13)

        lines += heading("ASSUMED")
        for assumed in _entries(output, "assumed"):
            lean = tag(_text(assumed, "lean")) if assumed.get("lean") else ""
            lines += wrapped(f"{_text(assumed, 'statement')}{lean}",
                             f"  {_text(assumed, 'source'):<15} ", " " * 18)

        lines += ["", *wrapped(VERDICT_WORDS.get(verdict, ""), "", "")]

    verdict_text = ", ".join(verdicts) or "none"
    worst = next((v for v in ("failed", "falsified", "undetermined", "contingent", "certified")
                  if v in verdicts), "undetermined")
    summary = f" {run_name}  verdict: {verdict_text} "
    lines.append(paint(summary.center(max(width, len(summary) + 10), "="), BOLD, VERDICT_COLORS[worst]))
    return "\n".join(lines) + "\n"
