"""The shape rules of docs/interfaces.md, section 4, on made-up shapes."""

import pytest

from epiform.engine.errors import UncoveredOperationError
from epiform.kinds.frame.shapes import Shape, group_by, left_join, leaves, list_shape

QUANT = Shape(("sample", "tx_id"), "tpm", frozenset({"tx_id"}))
TX2GENE = Shape("transcript_id", "gene_id", frozenset({"transcript_id"}))


def test_a_list_of_columns_nests_to_the_right() -> None:
    assert list_shape(["a", "b", "c"]) == ("a", ("b", "c"))
    assert leaves(list_shape(["a", "b", "c"])) == ("a", "b", "c")


def test_the_demo_join_and_group_by() -> None:
    joined = left_join(QUANT, TX2GENE, ["tx_id"], ["transcript_id"])
    assert joined == Shape(("sample", "tx_id"), ("tpm", "gene_id"), frozenset({"tx_id"}))
    grouped = group_by(joined, ["sample", "gene_id"], "tpm", "tpm")
    assert grouped == Shape(("sample", "gene_id"), "tpm", frozenset())


def test_a_join_on_two_columns_uses_the_whole_right_key() -> None:
    left = Shape(("a", ("b", "c")), ("x", "y"))
    right = Shape(("p", "q"), "z")
    assert left_join(left, right, ["c", "a"], ["p", "q"]).value == (("x", "y"), "z")
    with pytest.raises(UncoveredOperationError):
        left_join(left, right, ["c"], ["p"])
    with pytest.raises(UncoveredOperationError):
        left_join(left, right, ["c", "a"], ["q", "p"])


def test_a_join_from_a_value_column_or_with_a_name_clash_is_uncovered() -> None:
    with pytest.raises(UncoveredOperationError):
        left_join(Shape("k", "tx_id"), TX2GENE, ["tx_id"], ["transcript_id"])
    with pytest.raises(UncoveredOperationError):
        left_join(Shape(("sample", "tx_id"), "gene_id"), TX2GENE, ["tx_id"], ["transcript_id"])


def test_an_id_column_kept_as_a_group_stays_an_id_column() -> None:
    assert group_by(QUANT, ["tx_id"], "tpm", "total").ids == frozenset({"tx_id"})


def test_grouping_needs_a_value_column_to_aggregate() -> None:
    with pytest.raises(UncoveredOperationError):
        group_by(QUANT, ["sample"], "tx_id", "n")
    with pytest.raises(UncoveredOperationError):
        group_by(QUANT, ["nowhere"], "tpm", "tpm")
