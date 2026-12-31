"""Where a step was called from (dashboard spec, view 1; property D-P3)."""

import json
import subprocess
import sys
from pathlib import Path

from epiform.engine.places import Place, caller_place, places_json, span

SCRIPT = '''\
from epiform.engine.places import caller_place, span

class Table:
    def __init__(self, by=None): self.by = by
    def join(self, other): print("join", caller_place()); return self
    def group_by(self, *by): return Table(caller_place())
    def agg(self, what): print("agg", span(self.by, caller_place())); return self

t = Table()
out = (
    t.join(t)
    .group_by("a",
              "b")
    .agg(1)
)
'''


def test_each_call_of_a_chain_has_its_own_place(tmp_path: Path) -> None:
    script = tmp_path / "chain.py"
    script.write_text(SCRIPT)
    done = subprocess.run([sys.executable, str(script)], capture_output=True, text=True, check=True)
    join, agg = done.stdout.splitlines()
    assert f"line=11, column=4, end_line=11, end_column=13" in join
    assert "line=12," in agg and "end_line=14, end_column=11" in agg  # group_by through agg


def test_a_place_is_none_safe_and_spans_join() -> None:
    here = caller_place(1)
    assert here is not None and here.file == __file__
    assert span(None, here) == here and span(here, None) is None
    other = Place("other.py", 1, 0, 1, 5)
    assert span(other, here) == here  # places in different files are not joined


def test_places_are_written_in_characters_and_only_for_the_script() -> None:
    text = 'x = "é"; y = f(1)\n'
    start = len('x = "é"; y = '.encode())  # Python counts bytes; é takes two
    noted = (("urn:a", Place("s.py", 1, start, 1, start + 4)),
             ("urn:a", Place("s.py", 1, start, 1, start + 4)),
             ("urn:b", Place("helper.py", 3, 0, 3, 9)))
    written = json.loads(places_json(noted, "s.py", text))
    (place,) = written["places"]["urn:a"]  # the same place twice is kept once
    assert text[place["column"]:place["end_column"]] == "f(1)"
    assert "urn:b" not in written["places"]
