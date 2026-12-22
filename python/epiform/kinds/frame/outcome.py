"""What a load or a step on a frame produces, before it is recorded."""

from dataclasses import dataclass

import polars as pl

from epiform.engine import nodes
from epiform.kinds.frame.shapes import Shape


@dataclass(frozen=True)
class Outcome:
    """A new table and the nodes that record how it came about.

    Attributes
    ----------
    data : pl.DataFrame
        The rows.
    table : nodes.Table
        The table's node.
    shape : Shape
        Where the table's columns sit, in its key or in its value.
    record : tuple of nodes.Node
        Every node to record, in record order: for a load, the file, the
        operation, the table, its meaning, then the checks that passed; for
        a step, the operation, the table, then its checks.
    """

    data: pl.DataFrame
    table: nodes.Table
    shape: Shape
    record: tuple[nodes.Node, ...]
