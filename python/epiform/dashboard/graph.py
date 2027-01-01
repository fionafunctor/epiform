"""A run's record and the core release it names, as two graphs for the page.

Nothing here is worked out about a run. The record's entries and the core
release's entries are read as they are written; an entry becomes a node, a
statement whose value is another entry's identifier becomes a link, and every
other statement becomes a line of the node's details. The only additions are
a short label per node, which exists for the picture alone (dashboard spec,
the ownership rule).

The core release is the one file read from outside the run folder: the
record names its release, and a release is shipped with the library and
never changes.
"""

import json
from importlib import resources
from pathlib import Path

import pyoxigraph as pox

from epiform.dashboard.files import run_names
from epiform.engine.session import record_path

RDF_TYPE = "http://www.w3.org/1999/02/22-rdf-syntax-ns#type"
CORE = "urn:epiform:core:"


def _local(iri: str) -> str:
    """The last part of an identifier: ``"urn:epiform:vocab:IdSet"`` gives ``"IdSet"``."""
    for mark in ("#", "/", ":"):
        if mark in iri:
            iri = iri.rsplit(mark, 1)[1]
    return iri


def _shown(value: object) -> str:
    """A recorded value as one line of text."""
    return value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)


def _strings(value: object) -> list[str]:
    """Every text found in a recorded value, however deeply it is nested."""
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        return [text for item in value for text in _strings(item)]
    if isinstance(value, dict):
        return [text for item in value.values() for text in _strings(item)]
    return []


def _record_label(node: dict[str, object]) -> str:
    """A short name for a record entry, taken from what the entry itself says."""
    kind = node.get("@type")
    for key in {"Operation": "op", "File": "fileName", "Meaning": "kind", "Check": "check", "Run": "runName"}.get(
        str(kind), ""
    ).split():
        if isinstance(node.get(key), str):
            return str(node[key])
    return str(kind).lower()


def record_graph(record: dict[str, object], core_ids: frozenset[str]) -> dict[str, object]:
    """Read a run record as nodes and links.

    Parameters
    ----------
    record : dict
        The record as parsed JSON-LD: ``{"@context": ..., "@id": ..., "@graph": [...]}``.
    core_ids : frozenset of str
        The identifiers of the core release's entries, for example
        ``"urn:epiform:core:v1:idset:gencode-38-transcript-ids"``.

    Returns
    -------
    dict
        ``{"nodes": [...], "links": [...], "to_core": [...]}``. A node is
        ``{"id", "kind", "label", "details": [[name, text], ...]}``. A link is
        ``{"source", "target", "label"}`` with ``label`` the statement's name
        as the record writes it (``"used"``, ``"generatedBy"``). ``to_core``
        holds links of the same shape whose target is a core entry; one found
        inside a nested value is labelled with its path, as in ``"params.set"``.
    """
    found = record.get("@graph")
    entries = [e for e in found if isinstance(e, dict) and isinstance(e.get("@id"), str)] if isinstance(found, list) else []
    ids = {str(e["@id"]) for e in entries}
    nodes: list[dict[str, object]] = []
    links: list[dict[str, str]] = []
    to_core: list[dict[str, str]] = []
    for entry in entries:
        source = str(entry["@id"])
        details: list[list[str]] = []
        for name, value in entry.items():
            if name in ("@id", "@type"):
                continue
            if isinstance(value, str) and value in ids:
                links.append({"source": source, "target": value, "label": name})
            elif isinstance(value, str) and value in core_ids:
                to_core.append({"source": source, "target": value, "label": name})
            else:
                details.append([name, _shown(value)])
                if isinstance(value, dict):
                    for inner, held in value.items():
                        for text in _strings(held):
                            if text in core_ids:
                                to_core.append({"source": source, "target": text, "label": f"{name}.{inner}"})
        nodes.append({"id": source, "kind": str(entry.get("@type")), "label": _record_label(entry), "details": details})
    return {"nodes": nodes, "links": links, "to_core": to_core}


def core_graph(nquads: str, iri: str) -> dict[str, object]:
    """Read a core release as nodes and links.

    Parameters
    ----------
    nquads : str
        The text of the release file.
    iri : str
        The release's identifier, which is also its named graph, for example
        ``"urn:epiform:core:v1"``.

    Returns
    -------
    dict
        ``{"release": iri, "nodes": [...], "links": [...]}``, shaped as in
        ``record_graph``. A node's ``kind`` is the last part of its type
        (``"IdSet"``, or ``"no type stated"``), its ``label`` the last part of its identifier, and a
        name in ``details`` or on a link is the last part of the statement's
        predicate (``"checksumValue"``).
    """
    store = pox.Store()
    store.load(nquads, format=pox.RdfFormat.N_QUADS)
    stated: list[tuple[str, str, pox.NamedNode | pox.Literal]] = sorted(
        (
            (q.subject.value, q.predicate.value, q.object)
            for q in store.quads_for_pattern(None, None, None, pox.NamedNode(iri))
            if isinstance(q.subject, pox.NamedNode) and isinstance(q.object, pox.NamedNode | pox.Literal)
        ),
        key=lambda found: (found[0], found[1], found[2].value),
    )
    subjects = sorted({subject for subject, _, _ in stated})
    kinds = {s: _local(o.value) for s, p, o in stated if p == RDF_TYPE}
    details: dict[str, list[list[str]]] = {s: [] for s in subjects}
    links: list[dict[str, str]] = []
    for subject, predicate, target in stated:
        if predicate == RDF_TYPE:
            continue
        if isinstance(target, pox.NamedNode) and target.value in details:
            links.append({"source": subject, "target": target.value, "label": _local(predicate)})
        else:
            details[subject].append([_local(predicate), target.value])
    nodes = [
        {"id": s, "kind": kinds.get(s, "no type stated"), "label": _local(s), "details": details[s]} for s in subjects
    ]
    return {"release": iri, "nodes": nodes, "links": links}


def _kinds_by_name(record: dict[str, object], core_nodes: list[dict[str, object]]) -> list[dict[str, str]]:
    """Pair each meaning of a record with the core kind whose name it gives.

    A record's meaning states its kind as a name (``"kind": "TxQuant"``), not
    as an identifier, and the library finds the core entry by that name
    (``epiform.kb.core.kind``). The same lookup is done here so the picture
    can show the pairing; these are kept apart from the links the files write.
    """
    named: dict[str, str] = {}
    for node in core_nodes:
        details = node["details"]
        assert isinstance(details, list)
        if node["kind"] == "MeaningKind":
            named.update({text: str(node["id"]) for key, text in details if key == "kindName"})
    nodes = record["nodes"]
    assert isinstance(nodes, list)
    found: list[dict[str, str]] = []
    for node in nodes:
        if node["kind"] != "Meaning":
            continue
        for key, text in node["details"]:
            if key == "kind" and text in named:
                found.append({"source": str(node["id"]), "target": named[text], "label": "kind, by name"})
    return found


def run_graph(study_dir: Path, name: str) -> dict[str, object] | None:
    """Describe a run's record, and the core release it names, as graphs.

    Parameters
    ----------
    study_dir : Path
        The study directory.
    name : str
        The run's name, for example ``"a1-good"``.

    Returns
    -------
    dict or None
        ``None`` when the study has no such run. Otherwise
        ``{"run": name, "record": {...}, "core": {...} or None, "by_name": [...]}``
        with ``record`` as ``record_graph`` gives it and ``core`` as
        ``core_graph`` gives it. ``by_name`` holds links, shaped as the others,
        from each meaning of the record to the core kind whose name it gives;
        no file writes these as links. ``core`` is ``None`` when the record names no release or
        names one this library does not ship.
    """
    if name not in run_names(study_dir):
        return None
    record = json.loads(record_path(study_dir, name).read_text(encoding="utf-8"))
    if not isinstance(record, dict):
        return None
    entries = record.get("@graph")
    named = next(
        (str(e["core"]) for e in (entries if isinstance(entries, list) else [])
         if isinstance(e, dict) and e.get("@type") == "Run" and isinstance(e.get("core"), str)),
        None,
    )
    core: dict[str, object] | None = None
    if named is not None and named.startswith(CORE):
        source = resources.files("epiform.kb") / "releases" / f"{named.removeprefix(CORE)}.nq"
        if source.is_file():
            core = core_graph(source.read_text(encoding="utf-8"), named)
    core_nodes = [] if core is None else core["nodes"]
    assert isinstance(core_nodes, list)
    core_ids = frozenset(str(n["id"]) for n in core_nodes)
    drawn = record_graph(record, core_ids)
    return {"run": name, "record": drawn, "core": core, "by_name": _kinds_by_name(drawn, core_nodes)}
