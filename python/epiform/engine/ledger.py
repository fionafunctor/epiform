"""The ledger of one run.

A ledger holds the nodes a run has recorded, in the order they were first
recorded. It is an immutable value: recording a node gives a new ledger and
leaves the old one as it was.
"""

from dataclasses import dataclass

from epiform.engine.nodes import Node


class LedgerConflict(Exception):
    """Two different nodes claim the same identifier.

    Identifiers are fingerprints of content, so this means some content that
    differs between the two nodes is missing from the fingerprint. The
    message is the identifier.
    """


@dataclass(frozen=True)
class Ledger:
    """The nodes of one run.

    Attributes
    ----------
    nodes : tuple of Node
        The recorded nodes, in the order they were first recorded. No two
        have the same identifier.
    """

    nodes: tuple[Node, ...] = ()


def record(ledger: Ledger, node: Node) -> Ledger:
    """Add a node to a ledger.

    Parameters
    ----------
    ledger : Ledger
        The ledger so far. It is not changed.
    node : Node
        The node to record.

    Returns
    -------
    Ledger
        The ledger with ``node`` at its end. If an equal node is already
        there, the same ledger: repeating a step adds nothing to the record
        (spec P6).

    Raises
    ------
    LedgerConflict
        If a different node with the same identifier is already recorded.

    Examples
    --------
    >>> from epiform.engine.nodes import Column, Table
    >>> table = Table("ab" * 32, (Column("tx_id", "String"),))
    >>> once = record(Ledger(), table)
    >>> record(once, table) == once
    True
    """
    for existing in ledger.nodes:
        if existing.iri == node.iri:
            if existing == node:
                return ledger
            raise LedgerConflict(node.iri)
    return Ledger(ledger.nodes + (node,))
