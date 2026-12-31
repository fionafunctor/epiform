"""Where in a script a recorded step was called from.

Places are kept beside a run's record, never in it: they take no part in a
node's identity, so reformatting a script changes no node ID (dashboard spec,
property D-P3; prototype spec, P5).
"""

import json
import sys
from dataclasses import dataclass


@dataclass(frozen=True)
class Place:
    """A stretch of a source file, as Python reports it for a call.

    Attributes
    ----------
    file : str
        The file's path as Python knows it, for example
        ``"/home/jane/study/scripts/a1_good.py"``.
    line : int
        The first line, counted from 1.
    column : int
        The offset in that line where the stretch starts, counted from 0 in
        bytes of UTF-8, as Python reports it.
    end_line : int
        The last line, counted from 1.
    end_column : int
        The offset in the last line just past the stretch, in bytes.
    """

    file: str
    line: int
    column: int
    end_line: int
    end_column: int


def caller_place(depth: int = 2) -> Place | None:
    """The place of the call that is ``depth`` frames above this function.

    Parameters
    ----------
    depth : int, optional
        How many frames up. The default, 2, is the caller of the function
        that calls ``caller_place``: for a method ``Frame.join`` that calls
        it, the line of the script that wrote ``.join(...)``.

    Returns
    -------
    Place or None
        The call's place, or ``None`` when Python has no position for it
        (a prompt, or code compiled without positions).
    """
    frame = sys._getframe(depth)
    positions = list(frame.f_code.co_positions())
    index = frame.f_lasti // 2
    if index >= len(positions):
        return None
    line, end_line, column, end_column = positions[index]
    if line is None or end_line is None or column is None or end_column is None:
        return None
    return Place(frame.f_code.co_filename, line, column, end_line, end_column)


def span(first: Place | None, last: Place | None) -> Place | None:
    """One place from the start of ``first`` to the end of ``last``.

    Used for a step written as two calls, ``.group_by(...).agg(...)``.

    Parameters
    ----------
    first : Place or None
        The earlier call.
    last : Place or None
        The later call.

    Returns
    -------
    Place or None
        The joined place; ``last`` alone when ``first`` is unknown, is in
        another file or starts after it; ``None`` when ``last`` is unknown.

    Examples
    --------
    >>> span(Place("s.py", 3, 4, 3, 20), Place("s.py", 4, 4, 4, 30))
    Place(file='s.py', line=3, column=4, end_line=4, end_column=30)
    """
    if last is None or first is None or first.file != last.file:
        return last
    if (first.line, first.column) > (last.line, last.column):
        return last
    return Place(last.file, first.line, first.column, last.end_line, last.end_column)


def _characters(lines: list[str], line: int, column: int) -> int:
    """A byte offset in a line as a count of characters."""
    if not 1 <= line <= len(lines):
        return column
    return len(lines[line - 1].encode("utf-8")[:column].decode("utf-8", errors="ignore"))


def places_json(noted: tuple[tuple[str, Place], ...], file: str, text: str) -> str:
    """The text of a run's ``positions.json``.

    Parameters
    ----------
    noted : tuple of (str, Place)
        Each recorded node's IRI with a place it was called from, in the
        order noted. A node called from two places appears twice.
    file : str
        The script's path as Python knows it. Places in other files are
        left out, because only this file is kept with the run.
    text : str
        The script's text, used to turn byte offsets into character counts.

    Returns
    -------
    str
        JSON with one key per node IRI and a list of places under it, each
        with ``line`` and ``end_line`` counted from 1 and ``column`` and
        ``end_column`` counted from 0 in characters.

    Examples
    --------
    >>> print(places_json((("urn:x", Place("s.py", 1, 0, 1, 3)),), "s.py", "abc"))
    {
      "places": {
        "urn:x": [
          {
            "column": 0,
            "end_column": 3,
            "end_line": 1,
            "line": 1
          }
        ]
      },
      "script": "script.py"
    }
    """
    lines = text.splitlines()
    places: dict[str, list[dict[str, int]]] = {}
    for iri, place in noted:
        if place.file != file:
            continue
        entry = {
            "line": place.line, "column": _characters(lines, place.line, place.column),
            "end_line": place.end_line,
            "end_column": _characters(lines, place.end_line, place.end_column),
        }
        if entry not in places.setdefault(iri, []):
            places[iri].append(entry)
    return json.dumps({"script": "script.py", "places": places}, indent=2, sort_keys=True)
