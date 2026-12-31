"""Assembling the certificate of a run.

A certificate keeps three kinds of statement apart (spec M7, P16): what Lean
proved, what was checked on the data when the notebook ran, and what is
assumed. Everything said about a proof comes from Lean's report
(``LeanOutcome``); everything about checks and files comes from the run
record; the wording of guarantees comes from core. The sentences that
describe each run-time check are written here.
"""

import hashlib
import json

from epiform.engine import ids, nodes
from epiform.engine.record import from_jsonld
from epiform.generate.lean import Definition, Outline, outline
from epiform.kb import core as kb_core
from epiform.verify.outcome import LeanOutcome, ProvedStatement

CERTIFICATE_VERSION = "0"
LEAN_OUTPUT_FILE = "lean_output.txt"
AXIOM_ORDER = ("propext", "Classical.choice", "Quot.sound")
LICENSING_CHECKS = frozenset({"ids-in-declared-set", "key-rows-unique", "rows-complete"})
MEASUREMENT = (
    "Recorded values are treated as the quantities they estimate. Lean reasons over exact "
    "numbers; floating-point rounding and estimation error are outside the proof."
)
CHARACTERIZED = "The output agrees with the claimed meaning exactly at the rows where the condition holds."


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def axioms_in_order(axioms: tuple[str, ...]) -> list[str]:
    """Put axioms in the order a certificate lists them.

    Parameters
    ----------
    axioms : tuple of str
        Axiom names, in any order.

    Returns
    -------
    list of str
        Lean's three standard axioms first, in the order Lean prints them,
        then any others by name.

    Examples
    --------
    >>> axioms_in_order(("Quot.sound", "propext"))
    ['propext', 'Quot.sound']
    """
    return [a for a in AXIOM_ORDER if a in axioms] + sorted(set(axioms) - set(AXIOM_ORDER))


def _fill(template: str, release: int) -> str:
    return template.replace("{release}", str(release))


def _file_of(plan: Outline, op: nodes.Operation) -> nodes.File:
    return plan.reading.files[dict(op.inputs)["file"]]


def _loaded_meaning(plan: Outline, op: nodes.Operation) -> nodes.Meaning:
    table = plan.reading.tables[ids.table_iri(op.iri.rsplit(":", 1)[-1])]
    return plan.reading.meanings[table.meaning or ""]


def check_statement(plan: Outline, check: nodes.Check, op: nodes.Operation) -> str:
    """Say in words what a run-time check checked.

    Parameters
    ----------
    plan : Outline
        The record's outline.
    check : nodes.Check
        The check.
    op : nodes.Operation
        The step the check is about: a join or a load.

    Returns
    -------
    str
        One sentence, for example ``"No (sample, tx_id) pair appears twice
        in quant.parquet."``. A failed join check also says how many values
        failed.

    Raises
    ------
    KeyError
        If the check has a name this module has no sentence for.
    """
    params = json.loads(check.params)
    if op.op == "join":
        join = json.loads(op.params)
        left, right = ", ".join(join["left_on"]), ", ".join(join["right_on"])
        if check.check == "right-key-unique-and-non-null":
            return f"In the join, each {right} on the right appears once and is not null."
        if check.check == "left-keys-found-in-right":
            missing = "" if check.result == "pass" else (
                f" {check.count} distinct {left} values were not found.")
            return f"In the join, every {left} on the left was found on the right.{missing}"
        raise KeyError(check.check)
    file = _file_of(plan, op).file_name
    meaning = _loaded_meaning(plan, op)
    if check.check == "ids-carry-version":
        return f"Every {params['column']} in {file} carries a version suffix."
    if check.check == "ids-in-declared-set":
        id_set = next(s for s in plan.reading.core.id_sets if s.iri == params["set"])
        system = next(s for s in plan.reading.core.id_systems if s.iri == id_set.system)
        return (f"Every {params['column']} in {file} is a "
                f"{_fill(system.member_name, id_set.release)}.")
    if check.check == "key-rows-unique":
        return f"No ({', '.join(params['columns'])}) pair appears twice in {file}."
    if check.check == "rows-complete":
        parts = [f"a {role.name} in the file" if role.draws_from is None
                 else f"a release {meaning.release} {role.name} ID"
                 for role in plan.reading.kind(meaning).key_roles]
        return f"{file} has a row for every pair of {' and '.join(parts)}."
    raise KeyError(check.check)


def _checks(plan: Outline) -> list[dict[str, object]]:
    """List the checks on the steps the claim depends on: steps first, then loads."""
    needed = {ids.operation_iri(plan.reading.tables[d.table].operation_hash): d
              for d in plan.definitions}
    found = [(c, plan.reading.ops[c.about]) for c in plan.record.nodes
             if isinstance(c, nodes.Check) and c.about in needed]
    entries: list[dict[str, object]] = []
    for check, op in sorted(found, key=lambda pair: needed[pair[1].iri].loaded):
        entry: dict[str, object] = {
            "check": check.iri, "property": check.spec_property,
            "statement": check_statement(plan, check, op),
            "result": check.result, "count": check.count,
        }
        if check.check in LICENSING_CHECKS:
            meaning = _loaded_meaning(plan, op)
            entry["licenses"] = _fill(plan.reading.kind(meaning).lean_name, meaning.release)
        else:
            entry["used_in_proof"] = False
        entries.append(entry)
    return entries


def _assumed(plan: Outline) -> list[dict[str, object]]:
    """List what the output rests on without proof or check."""
    entries: list[dict[str, object]] = []
    for definition in plan.definitions:
        if not definition.loaded:
            continue
        op = plan.reading.ops[ids.operation_iri(
            plan.reading.tables[definition.table].operation_hash)]
        file = _file_of(plan, op)
        dataset = next((d for d in plan.reading.core.datasets if d.iri == file.identified_as), None)
        if dataset is not None:
            entries.append({
                "kind": "load-guarantee", "source": "knowledge-base", "file": file.iri,
                "identification_tier": file.identification_tier,
                "statement": f"{file.file_name} is the {dataset.full_name}: "
                             f"{dataset.load_guarantee}.",
                "lean": dataset.lean_type,
            })
        else:
            meaning = _loaded_meaning(plan, op)
            kind = plan.reading.kind(meaning)
            entries.append({
                "kind": "declared-meaning", "source": "user-declared", "file": file.iri,
                "statement": f"{file.file_name} holds {kind.holds}: "
                             f"{kind.guarantee.format(**dict(meaning.roles))}.",
                "lean": _fill(kind.lean_name, meaning.release),
            })
    entries.append({"kind": "measurement", "source": "inherent", "statement": MEASUREMENT})
    return entries


def _join_side(plan: Outline, table_iri: str, columns: list[str]) -> dict[str, object] | None:
    """Describe a join key column that holds IDs: its Lean type and release."""
    table = plan.reading.tables.get(table_iri)
    meaning = None if table is None else plan.reading.meanings.get(table.meaning or "")
    if meaning is None or len(columns) != 1:
        return None
    role_of = {column: role for role, column in meaning.roles}
    systems = {s.iri: s for s in plan.reading.core.id_systems}
    for role in plan.reading.kind(meaning).key_roles:
        if role.name == role_of.get(columns[0]) and role.draws_from in systems:
            return {"column": columns[0], "release": meaning.release,
                    "lean_type": _fill(systems[role.draws_from].lean_type, meaning.release)}
    return None


def _failure(plan: Outline, failed: Definition | None, generated: str) -> dict[str, object]:
    """Describe a generated file that Lean rejected."""
    entry: dict[str, object] = {
        "stage": "lean-type-check", "reason": "type-error",
        "lean_output": LEAN_OUTPUT_FILE, "generated_file_sha256": _sha256(generated),
    }
    if failed is None:
        return entry
    entry |= {"at_table": failed.table, "at_definition": f"{plan.namespace}.{failed.name}"}
    op = plan.reading.ops[ids.operation_iri(plan.reading.tables[failed.table].operation_hash)]
    if op.op == "join":
        inputs, params = dict(op.inputs), json.loads(op.params)
        left = _join_side(plan, inputs["left"], params["left_on"])
        right = _join_side(plan, inputs["right"], params["right_on"])
        if left is not None and right is not None and left["release"] != right["release"]:
            entry |= {"reason": "release-mismatch", "left": left, "right": right}
    return entry


def _proof_entry(
    statement: ProvedStatement, generated: str, proof: str | None
) -> dict[str, object]:
    # Origins in a fixed order: the proof, its goal, the labelled theorems, the axioms.
    known = {o.name: o for o in statement.origins}
    wanted = [statement.name, *([] if statement.goal is None else [statement.goal]),
              *statement.meaning_theorems, *statement.known_wrong_theorems,
              *axioms_in_order(statement.axioms)]
    return {
        "proof": statement.name, "axioms": axioms_in_order(statement.axioms),
        "origins": [{"name": o.name, "kind": o.kind, "module": o.module, "from": o.source}
                    for o in (known[name] for name in wanted if name in known)],
        "generated_file_sha256": _sha256(generated),
        "proof_file_sha256": None if proof is None else _sha256(proof),
    }


def build_certificate(
    record_jsonld: str, generated: str, proof: str | None, outcome: LeanOutcome
) -> dict[str, object]:
    """Assemble the certificate of a run.

    The verdict follows from what Lean reported. The generated file did not
    compile: ``failed``. A theorem proves the generated goal: ``certified``.
    A theorem states a characterization: ``contingent``. A theorem states a
    falsification: ``falsified``. Otherwise, including a proof file that was
    rejected: ``undetermined``.

    Parameters
    ----------
    record_jsonld : str
        The text of the run record.
    generated : str
        The text of the generated Lean file.
    proof : str or None
        The text of the proof file; ``None`` when there is none.
    outcome : LeanOutcome
        What Lean said about the two files.

    Returns
    -------
    dict of str to object
        The certificate (``docs/interfaces.md``, section 7) as JSON data.

    Raises
    ------
    epiform.engine.record.RecordError
        If the record's text is not a record, or was altered.
    epiform.generate.GenerationError
        If the record is one the generator refuses.
    """
    plan = outline(from_jsonld(record_jsonld))
    goal = f"{plan.namespace}.Goal_claim"
    generated_failed = outcome.failed_definition is not None or (
        not outcome.ok and not outcome.statements and proof is None)
    statements = outcome.statements if outcome.ok else ()
    proving = [s for s in statements if s.shape == "goal" and s.goal == goal]
    characterizing = [s for s in statements if s.shape == "characterizes"]
    falsifying = [s for s in statements if s.shape == "falsifies"]

    if generated_failed:
        verdict = "failed"
    elif proving:
        verdict = "certified"
    elif characterizing:
        verdict = "contingent"
    elif falsifying:
        verdict = "falsified"
    else:
        verdict = "undetermined"

    output: dict[str, object] = {
        "table": plan.claim.table,
        "claim": plan.claim.iri,
        "verdict": verdict,
        "meaning": {"kind": plan.kind.name, "release": plan.meaning.release,
                    "roles": dict(plan.meaning.roles)},
        "proved": [
            {"goal": goal, "meaning_theorems": list(s.meaning_theorems),
             **_proof_entry(s, generated, proof)}
            for s in proving
        ],
        "checked_at_run_time": _checks(plan),
        "assumed": _assumed(plan),
    }
    rows = next((r for r in outcome.rows_covered if r.goal == goal), None)
    if rows is not None:
        output["rows_covered"] = {"of": rows.of, "lean": rows.lean}
    if verdict == "contingent":
        first = characterizing[0]
        output["characterization"] = {
            "goal": goal, "statement": CHARACTERIZED, "condition": {"lean": first.condition},
            "known_wrong_theorems": list(first.known_wrong_theorems),
            **_proof_entry(first, generated, proof),
        }
    if verdict == "failed":
        failed = next((d for d in plan.definitions if d.name == outcome.failed_definition), None)
        output["failure"] = _failure(plan, failed, generated)

    return {
        "certificate_version": CERTIFICATE_VERSION,
        "run": plan.record.run.iri,
        "study": plan.record.run.study,
        "core": plan.record.run.core,
        "outputs": [output],
    }
