"""The ledger: recording is idempotent, ordered, and refuses conflicts."""

import pytest

from epiform.engine import ids, nodes
from epiform.engine.ledger import Ledger, LedgerConflict, record

RUN = "urn:epiform:run:s:r"
LOAD = nodes.Operation(RUN, "load_parquet", ids.EMPTY_OBJECT, (("file", "urn:epiform:file:sha256:ab"),))
TABLE = nodes.Table(LOAD.hash, (nodes.Column("x", "String"),))
PASSED = nodes.Check(LOAD.iri, "P8", "ids-carry-version", "pass", 0)


def test_an_empty_ledger_has_no_nodes() -> None:
    assert Ledger().nodes == ()


def test_recording_keeps_first_seen_order() -> None:
    ledger = record(record(Ledger(), LOAD), TABLE)
    assert ledger.nodes == (LOAD, TABLE)


def test_recording_does_not_change_the_old_ledger() -> None:
    before = record(Ledger(), LOAD)
    record(before, TABLE)
    assert before.nodes == (LOAD,)


def test_p6_recording_the_same_node_again_adds_nothing() -> None:
    once = record(record(Ledger(), LOAD), TABLE)
    again = record(record(once, LOAD), TABLE)
    assert again == once


def test_a_different_node_under_a_used_iri_is_refused() -> None:
    failed = nodes.Check(LOAD.iri, "P8", "ids-carry-version", "fail", 3)
    assert failed.iri == PASSED.iri
    with pytest.raises(LedgerConflict):
        record(record(Ledger(), PASSED), failed)
