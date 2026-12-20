"""Shared pieces for the acceptance tests.

The acceptance tests compare what Epiform produces with the approved golden
files in ``examples/tx2gene/golden/``. They were written before the code.

``pending.txt`` lists the tests whose code is not written yet. A listed test
is expected to fail; if it passes, the run fails until its line is removed.
Finishing a task means deleting its tests' lines from ``pending.txt``. The
tests themselves are never edited to make them pass.
"""

import hashlib
import os
from pathlib import Path

import pyoxigraph as pox
import pytest

REPO = Path(__file__).resolve().parents[2]
GOLDEN = REPO / "examples" / "tx2gene" / "golden"
DATA = REPO / "examples" / "tx2gene" / "data"
LEAN_DIR = REPO / "lean"
PENDING = Path(__file__).with_name("pending.txt")

CASES = {"a1": "a1-good", "a2": "a2-mean", "a3": "a3-release-19"}

DATA_FILES = {
    "gencode.v38.annotation.gtf.gz": "22020df0d3356e965868f4b193e89fa13e838b950a574349f7fcd461ac01c050",
    "gencode.v19.annotation.gtf.gz": "9909e8123a40eca090c3f8e501633f7cc65cd6c4adb83b95009745eca3564d70",
    "quant.parquet": "1f43bc1612aefe75142efb8d9b271c14e237f73d3bae16efe131311e517a9b1f",
}


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    pending = {
        line.strip()
        for line in PENDING.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.startswith("#")
    }
    for item in items:
        if item.nodeid in pending:
            item.add_marker(
                pytest.mark.xfail(strict=True, reason="code not written yet (pending.txt)")
            )


def golden_text(case: str, name: str) -> str:
    return (GOLDEN / case / name).read_text(encoding="utf-8")


def quads(record_jsonld: str) -> frozenset[str]:
    """The statements of a run record, as a set, for comparing two records."""
    store = pox.Store()
    store.load(record_jsonld, format=pox.RdfFormat.JSON_LD)
    return frozenset(str(q) for q in store.quads_for_pattern(None, None, None, None))


@pytest.fixture(scope="session")
def data_dir() -> Path:
    """The real input files. A missing or altered file fails the test."""
    for name, expected in DATA_FILES.items():
        path = DATA / name
        if not path.exists():
            pytest.fail(f"{path} is missing; see examples/tx2gene/README.md")
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            pytest.fail(f"{path} does not have the expected checksum")
    return DATA


@pytest.fixture
def study_dir(tmp_path: Path, data_dir: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """An empty study folder whose ``data`` folder holds the real inputs."""
    os.symlink(data_dir, tmp_path / "data")
    monkeypatch.chdir(tmp_path)
    return tmp_path
