"""A run's operations, each with what the run's files say about it.

Everything here is read: the operations and checks from the record, the
places from ``positions.json``, the meanings from ``meanings.json``, a
contingent run's condition from the certificate. The only
work done is putting side by side what those files say about one operation,
matched by the identifiers they share. A file that is missing leaves its
part empty (dashboard spec, properties D-P1 and D-P5).
"""

import json
from pathlib import Path

from epiform.dashboard.files import run_names
from epiform.engine.session import record_path, run_folder

TABLE = "urn:epiform:table:"


def _read(path: Path) -> dict[str, object] | None:
    if not path.is_file():
        return None
    found = json.loads(path.read_text(encoding="utf-8"))
    return found if isinstance(found, dict) else None


def _entries(holder: dict[str, object] | None, key: str) -> list[dict[str, object]]:
    found = None if holder is None else holder.get(key)
    return [e for e in found if isinstance(e, dict)] if isinstance(found, list) else []


def run_operations(study_dir: Path, name: str) -> dict[str, object] | None:
    """Describe a run's operations and its claim for the page.

    Parameters
    ----------
    study_dir : Path
        The study directory.
    name : str
        The run's name, for example ``"a2-mean"``.

    Returns
    -------
    dict or None
        ``None`` when the run has no finished record. Otherwise:

        * ``operations``: in the record's order, each with ``id``, ``op``
          (for example ``"join"``), ``params``, ``table`` (the table it
          makes), ``inputs`` (the tables it reads), ``places`` (where in
          the script it was called), ``checks`` (what was checked on the
          data), ``meaning`` (what Lean derived for its table, or ``None``)
          and ``failed`` (Lean rejected its definition);
        * ``claim``: ``id``, ``table``, ``places``, ``declared`` (the
          meaning as declared in the script: kind, release, roles),
          ``claimed`` and ``as_written`` (the claimed meaning as Lean
          prints it, or ``None``) and ``condition`` (for a contingent
          run, the condition as the certificate holds it, in Lean; else
          ``None``); ``None`` when the record has no claim;
        * ``has_positions`` and ``has_meanings``: whether those files
          exist, so the page can say why a part is empty;
        * ``failed_definition``: the Lean definition rejected, or ``None``.
    """
    if name not in run_names(study_dir):  # also keeps a made-up name from reaching other folders
        return None
    record = _read(record_path(study_dir, name))
    if record is None:
        return None
    folder = run_folder(study_dir, name)
    positions = _read(folder / "positions.json")
    meanings = _read(folder / "meanings.json")
    certificate = _read(folder / "certificate.json")
    conditions = {
        str(output.get("claim")): characterization.get("condition")
        for output in _entries(certificate, "outputs")
        if isinstance(characterization := output.get("characterization"), dict)
    }
    nodes = _entries(record, "@graph")

    noted = None if positions is None else positions.get("places")
    places: dict[str, object] = noted if isinstance(noted, dict) else {}
    derived = {str(t.get("table")): t for t in _entries(meanings, "tables")}
    claimed = {str(c.get("claim")): c for c in _entries(meanings, "claims")}
    failed_table = None if meanings is None else meanings.get("failed_table")
    made = {str(n.get("generatedBy")): str(n.get("@id")) for n in nodes if n.get("@type") == "Table"}
    declared = {str(n.get("@id")): n for n in nodes if n.get("@type") == "Meaning"}

    operations: list[dict[str, object]] = []
    for node in nodes:
        if node.get("@type") != "Operation":
            continue
        iri = str(node.get("@id"))
        table = made.get(iri)
        operations.append({
            "id": iri, "op": node.get("op"), "params": node.get("params"), "table": table,
            "inputs": [str(node[key]) for key in ("left", "right", "used")
                       if str(node.get(key, "")).startswith(TABLE)],
            "places": places.get(iri, []),
            "checks": [{"check": c.get("check"), "property": c.get("property"),
                        "result": c.get("result"), "count": c.get("count")}
                       for c in nodes if c.get("@type") == "Check" and c.get("about") == iri],
            "meaning": derived.get(str(table)),
            "failed": table is not None and table == failed_table,
        })

    claim: dict[str, object] | None = None
    for node in nodes:
        if node.get("@type") != "Claim":
            continue
        iri = str(node.get("@id"))
        meaning = declared.get(str(node.get("meaning")), {})
        found = claimed.get(iri, {})
        claim = {
            "id": iri, "table": node.get("table"), "places": places.get(iri, []),
            "declared": {"kind": meaning.get("kind"), "release": meaning.get("release"),
                         "roles": meaning.get("roles")},
            "claimed": found.get("claimed"), "as_written": found.get("as_written"),
            "condition": lean if isinstance(condition := conditions.get(iri), dict)
            and isinstance(lean := condition.get("lean"), str) else None,
        }
        break

    return {
        "operations": operations, "claim": claim,
        "has_positions": positions is not None, "has_meanings": meanings is not None,
        "failed_definition": None if meanings is None else meanings.get("failed_definition"),
    }
