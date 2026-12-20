"""The ledger of one run: its nodes, in the order they were first recorded.

A ledger is an immutable value. Recording a node gives a new ledger.
"""

from dataclasses import dataclass

from epiform.engine.nodes import Node


class LedgerConflict(Exception):
    """Two different nodes claim the same IRI."""


@dataclass(frozen=True)
class Ledger:
    nodes: tuple[Node, ...] = ()


def record(ledger: Ledger, node: Node) -> Ledger:
    """The ledger with ``node`` in it.

    Recording a node that is already there changes nothing, so repeating a
    step adds nothing to the record (spec P6). A different node under an IRI
    already in use is an error.
    """
    for existing in ledger.nodes:
        if existing.iri == node.iri:
            if existing == node:
                return ledger
            raise LedgerConflict(node.iri)
    return Ledger(ledger.nodes + (node,))
