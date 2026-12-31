"""The file of derived meanings: what Lean worked out for each table of a run.

The certificate says whether the claim holds. This file says what each table
means on the way there. It is written by the verify stage beside the
certificate, and changes nothing in it (dashboard spec, property D-P3).
"""

import json

from epiform.engine.record import from_jsonld
from epiform.generate.lean import outline
from epiform.verify.outcome import LeanOutcome

MEANINGS_VERSION = "0"
TIDIED_BY = (
    "projections of explicit pairs are reduced (true by definition)",
    "rewriting with the theorem true_and",
    "rewriting with the theorem Set.mem_ofPred_eq",
)


def build_meanings(record_jsonld: str, outcome: LeanOutcome) -> dict[str, object]:
    """Assemble a run's ``meanings.json`` from what Lean reported.

    Parameters
    ----------
    record_jsonld : str
        The text of the run's record.
    outcome : LeanOutcome
        What Lean said about the run's generated file.

    Returns
    -------
    dict
        ``tables``: one entry per table Lean gave a meaning for, in the
        order of the generated file, each with the table's identifier, its
        Lean definition, and ``keys``, ``values``, ``rows`` and ``meaning``
        as Lean prints them after tidying, with the untidied forms under
        ``as_derived``. ``claims``: the claimed meaning of each goal.
        ``conditions``: the condition of each characterization theorem in
        the proof file. Each formula is given as text and, under
        ``structure``, as a tree of nodes for a reader that draws it; a
        node of kind ``"named"`` carries the phrase written beside the
        Lean definition with ``@[words ...]``.
        ``failed_definition`` and ``failed_table``: the definition Lean
        rejected, if any, and its table; tables from it onwards have no
        entry.

    Raises
    ------
    epiform.generate.lean.GenerationError
        If the record is one the generator refuses.
    """
    plan = outline(from_jsonld(record_jsonld))
    by_name = {m.definition.rsplit(".", 1)[-1]: m for m in outcome.meanings}
    tables: list[dict[str, object]] = []
    for definition in plan.definitions:
        found = by_name.get(definition.name)
        if found is None:
            continue
        tables.append({
            "table": definition.table, "definition": definition.name,
            "keys": found.keys, "values": found.values, "rows": found.rows,
            "meaning": found.meaning, "as_derived": dict(found.as_derived),
            "structure": json.loads(found.structure),
        })
    claims: list[dict[str, object]] = [
        {"claim": plan.claim.iri, "goal": c.goal.rsplit(".", 1)[-1],
         "claimed": c.claimed, "as_written": c.as_written,
         "structure": json.loads(c.structure)}
        for c in outcome.claimed]
    conditions: list[dict[str, object]] = [
        {"theorem": c.theorem, "lean": c.lean, "structure": json.loads(c.structure)}
        for c in outcome.conditions]
    return {
        "meanings_version": MEANINGS_VERSION,
        "run": plan.record.run.iri,
        "tidied_by": list(TIDIED_BY),
        "failed_definition": outcome.failed_definition,
        "failed_table": next((d.table for d in plan.definitions
                              if d.name == outcome.failed_definition), None),
        "tables": tables,
        "claims": claims,
        "conditions": conditions,
    }
