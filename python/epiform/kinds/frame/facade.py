"""The wrapped data frame a notebook works with."""

from dataclasses import dataclass

import polars as pl

from epiform.engine import nodes
from epiform.engine.places import Place, caller_place, span
from epiform.engine.recorder import Recorder
from epiform.kinds.frame import steps
from epiform.kinds.frame.meaning import DfMeaning
from epiform.kinds.frame.outcome import Outcome
from epiform.kinds.frame.shapes import Shape


@dataclass(frozen=True)
class Frame:
    """A Polars data frame together with its place in the run record.

    A thin facade: the data stays in Polars, the logic of each step is in
    `epiform.kinds.frame.steps`, and the methods here record what the steps
    give back. Only the methods below exist; any other call on a frame is
    an ordinary ``AttributeError``.

    Attributes
    ----------
    data : pl.DataFrame
        The table's rows.
    table : nodes.Table
        The table's node in the run record.
    shape : Shape
        Where the table's columns sit, in its key or in its value.
    recorder : Recorder
        The run the table belongs to; steps on the frame are recorded there.
    """

    data: pl.DataFrame
    table: nodes.Table
    shape: Shape
    recorder: Recorder

    @staticmethod
    def recorded(outcome: Outcome, recorder: Recorder, place: Place | None = None) -> "Frame":
        """Record an outcome in a run and wrap its table.

        Parameters
        ----------
        outcome : Outcome
            A load or a step, not yet recorded.
        recorder : Recorder
            The run.
        place : Place, optional
            Where in the script the step was called from.

        Returns
        -------
        Frame
            The outcome's table, as part of the run.
        """
        recorder.record(*outcome.record)
        for node in outcome.record:
            if isinstance(node, nodes.Operation):
                recorder.note_place(node.iri, place)
        return Frame(outcome.data, outcome.table, outcome.shape, recorder)

    def _outcome(self) -> Outcome:
        return Outcome(self.data, self.table, self.shape, ())

    @property
    def _run(self) -> str:
        return self.recorder.session.run.iri

    def join(
        self,
        other: "Frame",
        left_on: str | list[str],
        right_on: str | list[str],
        how: str = "left",
    ) -> "Frame":
        """Left-join this table to a lookup table of the same run.

        Parameters
        ----------
        other : Frame
            The lookup table. The join must use its whole key.
        left_on, right_on : str or list of str
            The join columns on each side, for example ``"tx_id"`` and
            ``"transcript_id"``.
        how : str, default "left"
            Only ``"left"`` is covered.

        Returns
        -------
        Frame
            The joined table, without the ``right_on`` columns.

        Raises
        ------
        epiform.engine.errors.UncoveredOperationError
            If the join is outside the covered rules.
        ValueError
            If ``other`` belongs to another run.
        """
        if other.recorder is not self.recorder:
            raise ValueError("the two frames belong to different runs")
        left = [left_on] if isinstance(left_on, str) else left_on
        right = [right_on] if isinstance(right_on, str) else right_on
        outcome = steps.join(self._run, self._outcome(), other._outcome(), left, right, how)
        return Frame.recorded(outcome, self.recorder, caller_place())

    def group_by(self, *by: str) -> "GroupBy":
        """Group this table by some columns. Nothing is recorded until `GroupBy.agg`.

        Parameters
        ----------
        *by : str
            The grouping columns, for example ``"sample", "gene_id"``.

        Returns
        -------
        GroupBy
            The grouping, waiting for its aggregation.
        """
        return GroupBy(self, by, caller_place())

    def with_columns(self, *exprs: pl.Expr) -> "Frame":
        """Rewrite one value column in place.

        Parameters
        ----------
        *exprs : pl.Expr
            Exactly one expression, ``pl.col(c).log1p()`` for a value
            column ``c``, for example ``pl.col("tpm").log1p()``.

        Returns
        -------
        Frame
            The table with that column rewritten.

        Raises
        ------
        epiform.engine.errors.UndeclaredIdOperationError
            If an expression rewrites an ID column.
        epiform.engine.errors.UncoveredOperationError
            If the expression is outside the covered rules.
        """
        return Frame.recorded(
            steps.with_columns(self._run, self._outcome(), exprs), self.recorder, caller_place())

    def claim(self, meaning: DfMeaning) -> None:
        """Record what this table is claimed to mean, for Lean to prove.

        Parameters
        ----------
        meaning : DfMeaning
            The claimed meaning, for example
            ``ef.DfMeaning(kind="GeneQuant", release=38, roles={...})``.

        Raises
        ------
        epiform.engine.errors.MeaningError
            If the meaning does not fit core or the table's columns.
        """
        claimed = steps.claim(self._run, self.recorder.session.core, self._outcome(), meaning)
        self.recorder.record(*claimed)
        place = caller_place()
        for node in claimed:
            if isinstance(node, nodes.Claim):
                self.recorder.note_place(node.iri, place)


@dataclass(frozen=True)
class GroupBy:
    """A table grouped by some columns, before its aggregation.

    Attributes
    ----------
    frame : Frame
        The table.
    by : tuple of str
        The grouping columns, in the order written.
    place : Place, optional
        Where in the script ``.group_by(...)`` was written.
    """

    frame: Frame
    by: tuple[str, ...]
    place: Place | None = None

    def agg(self, *aggs: pl.Expr) -> Frame:
        """Aggregate each group.

        Parameters
        ----------
        *aggs : pl.Expr
            Exactly one aggregation, the sum or the mean of a value column,
            for example ``pl.col("tpm").sum()``.

        Returns
        -------
        Frame
            One row per group.

        Raises
        ------
        epiform.engine.errors.UncoveredOperationError
            If the aggregation is outside the covered rules.
        """
        outcome = steps.group_by_agg(self.frame._run, self.frame._outcome(), self.by, aggs)
        return Frame.recorded(outcome, self.frame.recorder, span(self.place, caller_place()))
