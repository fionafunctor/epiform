"""Writing a run's record: the JSON-LD file of ``docs/interfaces.md``, section 3.

One file per run, holding one named graph whose name is the run's
identifier. `to_jsonld` is pure: the same session gives the same text. The
file holds no data values and no paths.
"""

import json
from dataclasses import dataclass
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


class RecordError(Exception):
    """A record's text is not a run record, or a node in it does not have the
    identifier its content gives. The message says which."""


@dataclass(frozen=True)
class Record:
    """A run record, read back into values.

    Attributes
    ----------
    run : nodes.Run
        The run's node.
    nodes : tuple of nodes.Node
        Every other node, in the record's order.
    """

    run: nodes.Run
    nodes: tuple[nodes.Node, ...]


def _text(found: dict[str, Json], term: str) -> str:
    value = found.get(term)
    if not isinstance(value, str):
        raise RecordError(f"{found.get('@id')} has no text for {term}")
    return value


def _whole(found: dict[str, Json], term: str) -> int:
    value = found.get(term)
    if isinstance(value, bool) or not isinstance(value, int):
        raise RecordError(f"{found.get('@id')} has no whole number for {term}")
    return value


def _optional(found: dict[str, Json], term: str) -> str | None:
    return _text(found, term) if term in found else None


def _node(found: dict[str, Json], load_meanings: dict[str, str]) -> nodes.Node:
    kind = found.get("@type")
    if kind == "File":
        return nodes.File(_text(found, "fileName"), _text(found, "sha256"),
                          _whole(found, "sizeBytes"), _optional(found, "identifiedAs"),
                          _optional(found, "identificationTier"))
    if kind == "Operation":
        inputs = tuple(
            (role, _text(found, term))
            for role, term in (("left", "left"), ("right", "right"))
            if term in found)
        if "used" in found:
            used = _text(found, "used")
            inputs = (("file" if used.startswith("urn:epiform:file:") else "table", used),)
        polars = found.get("polarsExpr")
        return nodes.Operation(
            _text(found, "inRun"), _text(found, "op"), ids.canonical(found.get("params", {})),
            inputs, load_meanings.get(_text(found, "@id")),
            None if polars is None else ids.canonical(polars))
    if kind == "Table":
        columns = found.get("columns")
        if not isinstance(columns, list):
            raise RecordError(f"{found.get('@id')} has no columns")
        return nodes.Table(
            _text(found, "generatedBy").removeprefix("urn:epiform:op:"),
            tuple(nodes.Column(_text(c, "name"), _text(c, "dtype"))
                  for c in columns if isinstance(c, dict)),
            _optional(found, "meaning"), _optional(found, "meaningSource"))
    if kind == "Meaning":
        roles = found.get("roles")
        complete = found.get("complete")
        if not isinstance(roles, dict) or not isinstance(complete, bool | None):
            raise RecordError(f"{found.get('@id')} is not a meaning")
        return nodes.Meaning(
            _text(found, "kind"), _whole(found, "release"),
            tuple((role, column) for role, column in roles.items() if isinstance(column, str)),
            complete)
    if kind == "Check":
        return nodes.Check(
            _text(found, "about"), _text(found, "property"), _text(found, "check"),
            _text(found, "result"), _whole(found, "count"),
            ids.canonical(found.get("params", {})))
    if kind == "Claim":
        return nodes.Claim(_text(found, "inRun"), _text(found, "table"), _text(found, "meaning"))
    raise RecordError(f"{found.get('@id')} has unknown type {kind}")


def from_jsonld(text: str) -> Record:
    """Read a run record's text back into values.

    Every node's identifier is recomputed from its content and compared
    with the one written, so a record that was edited by hand is refused.

    Parameters
    ----------
    text : str
        A record as `to_jsonld` writes it; the layout does not matter.

    Returns
    -------
    Record
        The run and its nodes, in the record's order.

    Raises
    ------
    RecordError
        If the text is not a record, or a node's identifier does not match
        its content.
    """
    document = json.loads(text)
    graph = document.get("@graph") if isinstance(document, dict) else None
    if not isinstance(graph, list) or not graph or not all(isinstance(n, dict) for n in graph):
        raise RecordError("the text has no graph of nodes")
    first, rest = graph[0], graph[1:]
    software = first.get("software")
    if first.get("@type") != "Run" or not isinstance(software, list):
        raise RecordError("the record does not start with its run")
    run = nodes.Run(
        _text(first, "study"), _text(first, "runName"), _text(first, "core"),
        _text(first, "status"),
        tuple(nodes.Software(_text(s, "name"), _text(s, "version")) for s in software))
    # A load's identifier covers the meaning it attached, which the record
    # holds on the table the load generated.
    load_meanings = {
        _text(n, "generatedBy"): _text(n, "meaning")
        for n in rest if n.get("@type") == "Table" and "meaning" in n
    }
    read = tuple(_node(n, load_meanings) for n in rest)
    for found, node in zip([first, *rest], [run, *read], strict=True):
        if found.get("@id") != node.iri:
            raise RecordError(f"{found.get('@id')} does not match its content")
    if document.get("@id") != run.iri:
        raise RecordError("the graph is not named by its run")
    return Record(run, read)


def write(session: Session) -> Path:
    """Write a run's record to its place in the study folder.

    While the run has not finished the record is the file
    `epiform.engine.session.unfinished_path` names. When it has, the record
    is ``runs/<run name>/record.jsonld`` and the unfinished file is gone.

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
    unfinished.parent.mkdir(parents=True, exist_ok=True)
    draft = unfinished.with_name(unfinished.name + ".tmp")
    draft.write_text(to_jsonld(session), encoding="utf-8")
    if session.run.status != "finished":
        return draft.replace(unfinished)
    final = draft.replace(record_path(session.study_dir, name))
    unfinished.unlink(missing_ok=True)
    return final
