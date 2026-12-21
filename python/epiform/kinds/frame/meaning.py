"""What a user says a table means."""

from collections.abc import Mapping
from dataclasses import dataclass

from epiform.engine import nodes


@dataclass(frozen=True)
class DfMeaning:
    """The meaning of a data frame, as the user declares it.

    A meaning is checked against the data when it is attached to a loaded
    table. A meaning passed to ``claim`` is something to prove, and is not
    checked against the data.

    Parameters
    ----------
    kind : str
        A meaning kind core defines, for example ``"TxQuant"``.
    release : int
        The release the table's IDs belong to, for example ``38``.
    roles : Mapping[str, str]
        Which column plays which of the kind's roles, for example
        ``{"sample": "sample", "transcript": "tx_id", "value": "tpm"}``.
    complete : bool, optional
        ``True`` to claim the table has a row for every combination of its
        keys. Leave out to claim nothing.

    Examples
    --------
    >>> DfMeaning(kind="TxQuant", release=38, complete=True,
    ...           roles={"sample": "sample", "transcript": "tx_id", "value": "tpm"}).kind
    'TxQuant'
    """

    kind: str
    release: int
    roles: Mapping[str, str]
    complete: bool | None = None

    def node(self) -> nodes.Meaning:
        """Give the meaning as a node of a run record.

        Returns
        -------
        nodes.Meaning
            The same content, with the roles in the order they were written.
        """
        return nodes.Meaning(self.kind, self.release, tuple(self.roles.items()), self.complete)
