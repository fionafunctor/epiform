"""Reading Lean's output, without running Lean."""

import pytest

from epiform.verify.lean import failed_definition, module_name, read_inspection

GENERATED = "namespace Study.demo\n\ndef t_a (x : Nat) :=\n  x\n\ndef t_b (x : Nat) :=\n  t_a x\n"


def test_module_name_comes_from_the_namespace_line() -> None:
    assert module_name(GENERATED) == "Study_demo"
    with pytest.raises(ValueError):
        module_name("def x := 1\n")


def test_the_first_error_names_its_definition() -> None:
    output = "Study_demo.lean:7:2: error: boom\nStudy_demo.lean:4:2: error: later in the text\n"
    assert failed_definition(GENERATED, output, "Study_demo.lean") == "t_b"
    assert failed_definition(GENERATED, "warning only\n", "Study_demo.lean") is None


def test_inspection_lines_become_statements_in_file_order() -> None:
    output = "\n".join([
        'EPIFORM-INSPECT {"name":"S.second","line":30,"shape":"other","goal":null,'
        '"condition":null,"meaning_theorems":[],"known_wrong_theorems":[],"axioms":["propext"]}',
        'EPIFORM-INSPECT {"name":"S.first","line":12,"shape":"goal","goal":"S.Goal_claim",'
        '"condition":null,"meaning_theorems":["B","A"],"known_wrong_theorems":[],'
        '"axioms":["propext","Classical.choice"]}',
        'EPIFORM-ROWS {"goal":"S.Goal_claim","of":"(S.t).dom","lean":"fun k => True"}',
        'EPIFORM-AXIOMS ["S.cheat"]',
    ])
    statements, rows, declared = read_inspection(output)
    assert [s.name for s in statements] == ["S.first", "S.second"]
    assert statements[0].meaning_theorems == ("A", "B")
    assert statements[0].axioms == ("Classical.choice", "propext")
    assert rows[0].lean == "fun k => True"
    assert declared == ("S.cheat",)
