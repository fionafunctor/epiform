"""Writing a run's record: the JSON-LD file of ``docs/interfaces.md``, section 3.

One file per run, holding one named graph whose name is the run's
identifier. `to_jsonld` is pure: the same session gives the same text. The
file holds no data values and no paths.
"""

import json
from pathlib import Path

from epiform.engine import ids, nodes
from epiform.engine.ids import Json
from epiform.engine.session import Session, record_path, unfinished_path

CONTEXT: dict[str, Json] = {
    "prov": "http://www.w3.org/ns/prov#",
    "xsd": "http://www.w3.org/2001/XMLSchema#",
    "ef": "urn:epiform:vocab:",
    "Run": "ef:Run",
    "File": "ef:File",
    "Table": "ef:Table",
    "Operation": "ef:Operation",
    "Check": "ef:Check",
    "Meaning": "ef:Meaning",
    "Claim": "ef:Claim",
    "study": "ef:study",
    "core": {"@id": "ef:core", "@type": "@id"},
    "status": "ef:status",
    "runName": "ef:runName",
    "software": "ef:software",
    "name": "ef:name",
    "version": "ef:version",
    "op": "ef:op",
    "params": {"@id": "ef:params", "@type": "@json"},
    "polarsExpr": {"@id": "ef:polarsExpr", "@type": "@json"},
    "inRun": {"@id": "ef:inRun", "@type": "@id"},
    "used": {"@id": "prov:used", "@type": "@id"},
    "left": {"@id": "ef:left", "@type": "@id"},
    "right": {"@id": "ef:right", "@type": "@id"},
    "generatedBy": {"@id": "prov:wasGeneratedBy", "@type": "@id"},
    "columns": {"@id": "ef:columns", "@type": "@json"},
    "sha256": "ef:sha256",
    "fileName": "ef:fileName",
    "sizeBytes": {"@id": "ef:sizeBytes", "@type": "xsd:integer"},
    "identifiedAs": {"@id": "ef:identifiedAs", "@type": "@id"},
    "identificationTier": "ef:identificationTier",
    "meaning": {"@id": "ef:meaning", "@type": "@id"},
    "meaningSource": "ef:meaningSource",
    "kind": "ef:kind",
    "release": {"@id": "ef:release", "@type": "xsd:integer"},
    "roles": {"@id": "ef:roles", "@type": "@json"},
    "complete": {"@id": "ef:complete", "@type": "xsd:boolean"},
    "about": {"@id": "ef:about", "@type": "@id"},
    "check": "ef:check",
    "property": "ef:property",
    "result": "ef:result",
    "count": {"@id": "ef:count", "@type": "xsd:integer"},
    "table": {"@id": "ef:table", "@type": "@id"},
}
"""The inline context of every record: each term, and which values are
links, integers, booleans or JSON."""

INPUT_TERMS = {"file": "used", "table": "used", "left": "left", "right": "right"}


def _run(run: nodes.Run) -> dict[str, Json]:
    return {
        "@id": run.iri,
        "@type": "Run",
        "runName": run.name,
        "study": run.study,
        "core": run.core,
        "status": run.status,
        "software": [
            {"@id": s.iri, "name": s.name, "version": s.version} for s in run.software
        ],
    }


def node_json(node: nodes.Node) -> dict[str, Json]:
    """Give a recorded node as a JSON-LD object.

    Parameters
    ----------
    node : nodes.Node
        A file, operation, table, meaning, check or claim.

    Returns
    -------
    dict
        The object, with ``@id`` and ``@type`` first. Properties a node does
        not have (a table without a meaning, a check without settings) are
        left out.

    Examples
    --------
    >>> node_json(nodes.Claim("urn:epiform:run:s:r", "urn:epiform:table:ab",
    ...                       "urn:epiform:meaning:cd"))["@type"]
    'Claim'
    """
    out: dict[str, Json] = {"@id": node.iri}
    match node:
        case nodes.File():
            out |= {"@type": "File", "fileName": node.file_name, "sha256": node.sha256,
                    "sizeBytes": node.size_bytes}
            if node.identified_as is not None:
                out["identifiedAs"] = node.identified_as
            if node.identification_tier is not None:
                out["identificationTier"] = node.identification_tier
        case nodes.Operation():
            out |= {"@type": "Operation", "inRun": node.in_run, "op": node.op}
            for role, target in node.inputs:
                out[INPUT_TERMS[role]] = target
            out["params"] = json.loads(node.params)
            if node.polars_expr is not None:
                out["polarsExpr"] = json.loads(node.polars_expr)
        case nodes.Table():
            out |= {"@type": "Table", "generatedBy": ids.operation_iri(node.operation_hash),
                    "columns": [{"name": c.name, "dtype": c.dtype} for c in node.columns]}
            if node.meaning is not None:
                out["meaning"] = node.meaning
            if node.meaning_source is not None:
                out["meaningSource"] = node.meaning_source
        case nodes.Meaning():
            out |= {"@type": "Meaning", "kind": node.kind, "release": node.release,
                    "roles": dict(node.roles)}
            if node.complete is not None:
                out["complete"] = node.complete
        case nodes.Check():
            out |= {"@type": "Check", "about": node.about, "property": node.spec_property,
                    "check": node.check}
            params: Json = json.loads(node.params)
            if params:
                out["params"] = params
            out |= {"result": node.result, "count": node.count}
        case nodes.Claim():
            out |= {"@type": "Claim", "inRun": node.in_run, "table": node.table,
                    "meaning": node.meaning}
    return out


def to_jsonld(session: Session) -> str:
    """Give a run's record as JSON-LD text.

    Parameters
    ----------
    session : Session
        The run, with what it has recorded so far.

    Returns
    -------
    str
        The record: the inline context, the run's identifier as the graph's
        name, then the run's node and every recorded node in order.
    """
    graph: list[Json] = [_run(session.run)]
    graph.extend(node_json(node) for node in session.ledger.nodes)
    document: dict[str, Json] = {"@context": CONTEXT, "@id": session.run.iri, "@graph": graph}
    return json.dumps(document, indent=2, ensure_ascii=False) + "\n"


def write(session: Session) -> Path:
    """Write a run's record to its place in the study folder.

    While the run has not finished the record is the file
    `epiform.engine.session.unfinished_path` names. When it has, the record
    is ``staging/<run name>.jsonld`` and the unfinished file is gone.

    Either file only ever changes by a rename of a completely written
    file. So at every moment a record on disk is whole, and it holds every
    node of each step it holds: a step is recorded entirely or not at all.

    Parameters
    ----------
    session : Session
        The run.

    Returns
    -------
    Path
        The file that now holds the record.
    """
    name = session.run.name
    unfinished = unfinished_path(session.study_dir, name, session.started)
    unfinished.parent.mkdir(exist_ok=True)
    draft = unfinished.with_name(unfinished.name + ".tmp")
    draft.write_text(to_jsonld(session), encoding="utf-8")
    if session.run.status != "finished":
        return draft.replace(unfinished)
    final = draft.replace(record_path(session.study_dir, name))
    unfinished.unlink(missing_ok=True)
    return final
