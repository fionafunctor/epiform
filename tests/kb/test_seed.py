"""The committed core release is what the seed script writes from the real files."""

from importlib import resources
from pathlib import Path

import pytest

from epiform.kb import seed_v1

DATA = Path(__file__).resolve().parents[2] / "examples" / "tx2gene" / "data"


def test_the_seed_script_reproduces_the_release_file() -> None:
    for release in (38, 19):
        if not (DATA / f"gencode.v{release}.annotation.gtf.gz").exists():
            pytest.fail(f"input files are missing from {DATA}; see examples/tx2gene/README.md")
    committed = (resources.files("epiform.kb") / "releases" / "v1.nq").read_text(encoding="utf-8")
    assert seed_v1.build(DATA) == committed


def test_writing_is_deterministic_and_sorted() -> None:
    statements = seed_v1.vocabulary_statements()
    text = seed_v1.to_nquads(statements)
    assert text == seed_v1.to_nquads(tuple(reversed(statements)))
    lines = text.splitlines()
    assert lines == sorted(lines)
    assert all(line.endswith(" <urn:epiform:core:v1> .") for line in lines)


def test_a_file_with_another_checksum_is_not_onboarded(tmp_path: Path) -> None:
    fake = tmp_path / "gencode.v38.annotation.gtf.gz"
    fake.write_bytes(b"not the published file")
    with pytest.raises(ValueError, match="published checksum"):
        seed_v1.dataset_statements(38, fake)
