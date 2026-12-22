"""The holder of a run in progress: the engine's one mutable object.

A `Recorder` keeps a run's immutable session up to date and its record file
in step with it. The run object and every frame made in the run share one
recorder, so a step on a frame is recorded in the run the frame came from.
"""

from epiform.engine import nodes, record
from epiform.engine.errors import RunFinishedError
from epiform.engine.session import Session, finished, record_nodes


class Recorder:
    """A run in progress and its record file.

    The record file is written when the recorder is made and again after
    every change, under a name that carries the start time and ends in
    ``.unfinished``. Finishing renames it. A run that stops early therefore
    leaves a record of what it did that cannot be mistaken for a finished
    one, and that a later run of the same name does not replace.

    Parameters
    ----------
    session : Session
        The session the run starts with.

    Attributes
    ----------
    session : Session
        The session as it stands now.
    """

    def __init__(self, session: Session) -> None:
        self.session = session
        record.write(session)

    def record(self, *new: nodes.Node) -> None:
        """Record nodes in the run and in its file.

        Parameters
        ----------
        *new : nodes.Node
            The nodes, in the order they should appear.

        Raises
        ------
        RunFinishedError
            If the run has finished.
        epiform.engine.ledger.LedgerConflict
            If a node clashes with one already recorded.
        """
        if self.session.run.status == "finished":
            raise RunFinishedError(f"run {self.session.run.name} has finished")
        self.session = record_nodes(self.session, *new)
        record.write(self.session)

    def finish(self) -> None:
        """Mark the run finished in its record. Nothing can be recorded afterwards.

        Raises
        ------
        RunFinishedError
            If the run has already finished.
        """
        if self.session.run.status == "finished":
            raise RunFinishedError(f"run {self.session.run.name} has finished")
        self.session = finished(self.session)
        record.write(self.session)
