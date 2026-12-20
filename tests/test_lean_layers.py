"""The Lean import-layer rule (AGENTS.md, "Layers").

A file under ``lean/Epiform/<Layer>/`` may import only from its own layer or
from the layers before it in ``LAYERS``. A violation fails this test, and so
fails the build.
"""

import re
from pathlib import Path

LAYERS = ("Core", "Quantity", "Domain", "Source", "Demo")
LEAN_ROOT = Path(__file__).resolve().parents[1] / "lean"
IMPORT = re.compile(r"^(?:(?:public|private|meta)\s+)*import\s+(?:all\s+)?(\S+)", re.MULTILINE)


def violations(module: str, text: str) -> tuple[str, ...]:
    """The imports of one module that break the layer rule.

    ``module`` is a dotted name such as ``Epiform.Domain.Rna.Tpm``.
    """
    parts = module.split(".")
    if len(parts) < 3 or parts[1] not in LAYERS:
        return (f"{module}: not in a known layer",)
    own = LAYERS.index(parts[1])
    found = []
    for imported in IMPORT.findall(text):
        target = imported.split(".")
        if target[0] != "Epiform":
            continue
        if len(target) < 3 or target[1] not in LAYERS:
            found.append(f"{module} imports {imported}: not in a known layer")
        elif LAYERS.index(target[1]) > own:
            found.append(f"{module} ({parts[1]}) imports {imported} ({target[1]})")
    return tuple(found)


def tree_violations(lean_root: Path) -> tuple[str, ...]:
    found: list[str] = []
    for path in sorted((lean_root / "Epiform").rglob("*.lean")):
        module = ".".join(path.relative_to(lean_root).with_suffix("").parts)
        found.extend(violations(module, path.read_text(encoding="utf-8")))
    return tuple(found)


def test_the_lean_package_follows_the_layer_rule() -> None:
    assert tree_violations(LEAN_ROOT) == ()


def test_every_layer_has_files() -> None:
    assert all(any((LEAN_ROOT / "Epiform" / layer).rglob("*.lean")) for layer in LAYERS)


def test_an_import_from_a_later_layer_is_a_violation() -> None:
    text = "import Mathlib\nimport Epiform.Domain.Rna.Tpm\n"
    assert violations("Epiform.Core.Table", text) == (
        "Epiform.Core.Table (Core) imports Epiform.Domain.Rna.Tpm (Domain)",)


def test_imports_from_the_same_or_an_earlier_layer_are_allowed() -> None:
    text = "import Epiform.Core.Table\npublic import Epiform.Quantity.Abundance.Basic\n"
    assert violations("Epiform.Quantity.Abundance.KnownWrong", text) == ()


def test_a_file_outside_the_layers_is_a_violation() -> None:
    assert violations("Epiform.Misc.Thing", "") == ("Epiform.Misc.Thing: not in a known layer",)
    assert violations("Epiform.Demo.X", "import Epiform.Helpers\n") == (
        "Epiform.Demo.X imports Epiform.Helpers: not in a known layer",)
