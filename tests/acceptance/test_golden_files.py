"""The golden files agree with themselves. These tests pass from the start."""

import hashlib
import json
import subprocess
import sys

import pytest

from .conftest import CASES, GOLDEN, golden_text, quads


@pytest.mark.parametrize("case", sorted(CASES))
def test_record_is_one_named_graph_without_blank_nodes(case: str) -> None:
    statements = quads(golden_text(case, "run.jsonld"))
    graph = f"<urn:epiform:run:tx2gene-demo:{CASES[case]}>"
    assert statements
    assert all(s.endswith(f" {graph}") for s in statements)
    assert not any("_:" in s for s in statements)


@pytest.mark.parametrize("case", sorted(CASES))
def test_node_ids_rederive(case: str) -> None:
    out = subprocess.run(
        [sys.executable, str(GOLDEN / case / "node_ids.py")],
        check=True, capture_output=True, text=True,
    ).stdout
    record = golden_text(case, "run.jsonld")
    ids = [line.split()[1] for line in out.splitlines()]
    assert len(ids) == 14
    assert all(i in record for i in ids)


@pytest.mark.parametrize("case", sorted(CASES))
def test_certificate_checksums_match_the_lean_files(case: str) -> None:
    certificate = golden_text(case, "certificate.json")
    for name in ("Study_tx2gene_demo.lean", "Study_tx2gene_demo_Proof.lean"):
        path = GOLDEN / case / "lean" / name
        if path.exists():
            assert hashlib.sha256(path.read_bytes()).hexdigest() in certificate
    json.loads(certificate)


def test_upstream_nodes_are_shared_between_a1_and_a2() -> None:
    """Same content, same ID: A2 differs from A1 only from the group-by on."""
    a1 = json.loads(golden_text("a1", "run.jsonld"))["@graph"]
    a2 = json.loads(golden_text("a2", "run.jsonld"))["@graph"]
    ops1 = {n["op"]: n["@id"] for n in a1 if n.get("@type") == "Operation"}
    ops2 = {n["op"]: n["@id"] for n in a2 if n.get("@type") == "Operation"}
    for op in ("load_gtf", "load_parquet", "join"):
        assert ops1[op] == ops2[op]
    assert ops1["group_by_agg"] != ops2["group_by_agg"]
