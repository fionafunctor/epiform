"""The wrapped data frame a notebook works with."""

from dataclasses import dataclass

import polars as pl

from epiform.engine import nodes
from epiform.engine.session import Recorder


@dataclass(frozen=True)
class Frame:
    """A Polars data frame together with its place in the run record.

    A thin facade: the data stays in Polars, and the record says what the
    table is and where it came from.

    Attributes
    ----------
    data : pl.DataFrame
        The table's rows.
    table : nodes.Table
        The table's node in the run record.
    recorder : Recorder
        The run the table belongs to; steps on the frame are recorded there.
    """

    data: pl.DataFrame
    table: nodes.Table
    recorder: Recorder
