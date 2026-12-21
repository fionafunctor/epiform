"""The checks made when a meaning is attached, on small made-up tables."""

import polars as pl

from epiform.kinds.frame import checks

TABLE = pl.DataFrame({
    "sample": ["s1", "s1", "s2", "s2"],
    "tx_id": ["ENST1.1", "ENST2.3", "ENST1.1", "ENST2.3"],
})


def test_a_sound_table_passes_every_check() -> None:
    assert checks.unversioned_ids(TABLE, "tx_id") == 0
    assert checks.unknown_ids(TABLE, "tx_id", frozenset({"ENST1.1", "ENST2.3", "ENST9.1"})) == 0
    assert checks.repeated_keys(TABLE, ("sample", "tx_id")) == 0
    assert checks.missing_rows(TABLE, ("sample", "tx_id"), (None, 2)) == 0


def test_unversioned_ids_are_counted_once_each() -> None:
    table = pl.DataFrame({"tx_id": ["ENST1", "ENST1", "ENST2.1", "ENST3", "ENST4.1_PAR_Y"]})
    assert checks.unversioned_ids(table, "tx_id") == 2


def test_unknown_ids_are_counted_once_each() -> None:
    assert checks.unknown_ids(TABLE, "tx_id", frozenset({"ENST1.1"})) == 1
    assert checks.unknown_ids(TABLE, "tx_id", frozenset()) == 2


def test_a_repeated_key_is_counted_once_however_often_it_repeats() -> None:
    table = pl.concat([TABLE, TABLE.head(1), TABLE.head(1)])
    assert checks.repeated_keys(table, ("sample", "tx_id")) == 1


def test_missing_rows_are_counted_against_the_size_of_the_enumerated_set() -> None:
    # Two samples appear and the set has three transcripts: six pairs expected.
    assert checks.missing_rows(TABLE, ("sample", "tx_id"), (None, 3)) == 2
    assert checks.missing_rows(TABLE.head(3), ("sample", "tx_id"), (None, 2)) == 1
