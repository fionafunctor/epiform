"""From a run record to the generated Lean file.

The generator reads two things: the run record, and the core release the
record names. Every piece of Lean text that is specific to a kind, a file or
an assumption comes from core; the record says which of them the run used
and how its steps connect. The generator assembles. It writes no proofs, and
it never sees data.

The same record gives the same text, byte for byte (spec P12).
"""

import json
import re
import textwrap
from dataclasses import dataclass

from epiform.engine import ids, nodes
from epiform.engine.record import Record, from_jsonld
from epiform.kb import core as kb_core
from epiform.kinds.frame import shapes

DEFINITION_NAMES = {
    "load_gtf": "t_load_gtf",
    "load_parquet": "t_load_parquet",
    "join": "t_join",
    "group_by_agg": "t_group",
    "with_columns": "t_with_columns",
}
AGGREGATIONS = {"sum": "groupSum", "mean": "groupMean"}
REWRITES = {"log1p": "Real.log (1 + ({x} : ℝ))"}
WIDTH = 79


class GenerationError(Exception):
    """A record cannot be turned into Lean. The message says why."""


@dataclass(frozen=True)
class Hypothesis:
    """What a definition is handed: a loaded table, as a Lean binder.

    Attributes
    ----------
    name : str
        For example ``"quant"``.
    lean_type : str
        The load guarantee, for example ``"TxQuant W"``.
    """

    name: str
    lean_type: str


@dataclass(frozen=True)
class Definition:
    """One table of the record, as a Lean definition.

    Attributes
    ----------
    name : str
        For example ``"t_join"``.
    table : str
        The table's identifier.
    comment : tuple of str
        The lines of the definition's comment after the identifier.
    hypotheses : tuple of Hypothesis
        The loaded tables the definition depends on, left inputs first.
    assumes : frozenset of (str, int or None)
        The assumptions the definition depends on: identifier and release.
    body : str
        The Lean expression.
    shape : shapes.Shape
        Where the table's columns sit.
    loaded : bool
        Whether the table was loaded from a file.
    """

    name: str
    table: str
    comment: tuple[str, ...]
    hypotheses: tuple[Hypothesis, ...]
    assumes: frozenset[tuple[str, int | None]]
    body: str
    shape: shapes.Shape
    loaded: bool


def _fill(template: str, release: int) -> str:
    return template.replace("{release}", str(release))


def _call(op: nodes.Operation) -> str:
    """Write a step as the notebook wrote it, for a comment."""
    params = json.loads(op.params)
    if op.op == "group_by_agg":
        by = ", ".join(json.dumps(c) for c in params["by"])
        aggs = ", ".join(f'{a["function"]}({json.dumps(a["column"])})' for a in params["aggs"])
        return f"group_by({by}).agg({aggs})"
    if op.op == "with_columns":
        return "with_columns({})".format(", ".join(
            f'{e["function"]}({json.dumps(e["column"])})' for e in params["exprs"]))
    arguments = ", ".join(f"{k}={json.dumps(v)}" for k, v in params.items())
    return f"{op.op}({arguments})"


@dataclass(frozen=True)
class Reading:
    """A record and its core, indexed by identifier. Nothing here changes."""

    core: kb_core.Core
    tables: dict[str, nodes.Table]
    ops: dict[str, nodes.Operation]
    files: dict[str, nodes.File]
    meanings: dict[str, nodes.Meaning]
    assumptions: dict[str, kb_core.Assumption]

    @staticmethod
    def of(record: Record, core: kb_core.Core) -> "Reading":
        return Reading(
            core,
            {n.iri: n for n in record.nodes if isinstance(n, nodes.Table)},
            {n.iri: n for n in record.nodes if isinstance(n, nodes.Operation)},
            {n.iri: n for n in record.nodes if isinstance(n, nodes.File)},
            {n.iri: n for n in record.nodes if isinstance(n, nodes.Meaning)},
            {a.iri: a for a in core.assumptions},
        )

    def ancestors(self, table_iri: str) -> frozenset[str]:
        """Name a table and every table it was computed from."""
        table = self.tables.get(table_iri)
        op = None if table is None else self.ops.get(ids.operation_iri(table.operation_hash))
        if op is None:
            return frozenset({table_iri})
        return frozenset({table_iri}).union(
            *(self.ancestors(i) for _, i in op.inputs if i in self.tables))

    def assumed(self, wanted: tuple[str, ...], release: int) -> frozenset[tuple[str, int | None]]:
        """Close a set of assumptions under what they depend on."""
        found: set[tuple[str, int | None]] = set()
        todo = list(wanted)
        while todo:
            entry = self.assumptions.get(todo.pop())
            if entry is None:
                raise GenerationError("core names an assumption it does not define")
            found.add((entry.iri, release if "{release}" in entry.binder else None))
            todo.extend(entry.depends_on)
        return frozenset(found)

    def kind(self, meaning: nodes.Meaning) -> kb_core.MeaningKind:
        kind = kb_core.kind(self.core, meaning.kind)
        if kind is None:
            raise GenerationError(f"core has no meaning kind {meaning.kind}")
        return kind

    def variables(self, assumes: frozenset[tuple[str, int | None]]) -> tuple[str, ...]:
        """Name the variables a use of a definition passes, in declaration order."""
        return tuple(
            entry.variable for entry, _ in declaration_order(self.assumptions, assumes)
            if not entry.binder.startswith("{"))

    def use(self, definition: Definition) -> str:
        parts = (definition.name, *self.variables(definition.assumes),
                 *(h.name for h in definition.hypotheses))
        return "(" + " ".join(parts) + ")"

    def build(self, table_iri: str) -> Definition:
        """Write one table as a definition, from the definitions of its inputs."""
        table = self.tables.get(table_iri)
        op = None if table is None else self.ops.get(ids.operation_iri(table.operation_hash))
        if table is None or op is None:
            raise GenerationError(f"the record does not say where {table_iri} came from")
        name = DEFINITION_NAMES.get(op.op)
        if name is None:
            raise GenerationError(f"{op.op} has no Lean translation")
        inputs = dict(op.inputs)
        params = json.loads(op.params)

        if op.op in ("load_gtf", "load_parquet"):
            meaning = self.meanings.get(table.meaning or "")
            if meaning is None:
                raise GenerationError(f"{table_iri} was loaded without a meaning")
            shape = shapes.of_kind(self.kind(meaning), dict(meaning.roles))
            if op.op == "load_gtf":
                return self._loaded_gtf(name, table_iri, op, inputs["file"], shape)
            return self._loaded_parquet(name, table_iri, meaning, shape)

        if op.op == "join":
            left, right = self.build(inputs["left"]), self.build(inputs["right"])
            if params["how"] != "left":
                raise GenerationError(f'a {params["how"]} join has no Lean translation')
            shape = shapes.left_join(left.shape, right.shape, params["left_on"], params["right_on"])
            key = shapes.join_key(left.shape, params["left_on"])
            hypotheses = left.hypotheses + tuple(
                h for h in right.hypotheses if h not in left.hypotheses)
            return Definition(
                name, table_iri, (f"`{_call(op)}`.",), hypotheses,
                left.assumes | right.assumes,
                f"{self.use(left)}.leftJoin ({key}) {self.use(right)}", shape, False)

        source = self.build(inputs["table"])
        if op.op == "with_columns":
            if len(params["exprs"]) != 1 or params["exprs"][0]["function"] not in REWRITES:
                raise GenerationError("this column rewrite has no Lean translation")
            expr = params["exprs"][0]
            rewritten = shapes.value_map(
                source.shape, expr["column"], REWRITES[expr["function"]])
            return Definition(
                name, table_iri, (f"`{_call(op)}`.",), source.hypotheses, source.assumes,
                f"{self.use(source)}.mapValues ({rewritten})", source.shape, False)
        if len(params["aggs"]) != 1 or params["aggs"][0]["function"] not in AGGREGATIONS:
            raise GenerationError("this aggregation has no Lean translation")
        agg = params["aggs"][0]
        shape = shapes.group_by(source.shape, params["by"], agg["column"], agg["output"])
        key = shapes.group_key(source.shape, params["by"])
        val = shapes.value_of(source.shape, agg["column"])
        return Definition(
            name, table_iri, (f"`{_call(op)}`.",), source.hypotheses, source.assumes,
            f"{self.use(source)}.{AGGREGATIONS[agg['function']]} ({key}) ({val})", shape, False)

    def _loaded_gtf(
        self, name: str, table_iri: str, op: nodes.Operation, file_iri: str, shape: shapes.Shape
    ) -> Definition:
        file = self.files.get(file_iri)
        dataset = next((d for d in self.core.datasets
                        if file is not None and d.iri == file.identified_as), None)
        if file is None or dataset is None:
            raise GenerationError(f"{file_iri} is not a file core trusts")
        entry = kb_core.loaded_table(self.core, dataset.iri, op.op, op.params)
        if entry is None:
            raise GenerationError(f"core gives no meaning for {_call(op)}")
        tier = (file.identification_tier or "").replace("-", " ")
        return Definition(
            name, table_iri,
            (f"File identified as {dataset.short_name} (tier: {tier}).", f"`{_call(op)}`."),
            (Hypothesis(entry.lean_binder, dataset.lean_type),),
            self.assumed(dataset.lean_assumes, dataset.release),
            entry.lean_term, shape, True)

    def _loaded_parquet(
        self, name: str, table_iri: str, meaning: nodes.Meaning, shape: shapes.Shape
    ) -> Definition:
        kind = self.kind(meaning)
        if kind.lean_binder is None:
            raise GenerationError(f"{kind.name} is not a kind a table can be loaded with")
        complete = ", complete" if meaning.complete else ""
        return Definition(
            name, table_iri,
            (f"Meaning declared by the user: `{kind.name}`, release {meaning.release}{complete}.",),
            (Hypothesis(kind.lean_binder, _fill(kind.lean_name, meaning.release)),),
            self.assumed(kind.lean_assumes, meaning.release),
            kind.lean_binder, shape, True)


def declaration_order(
    assumptions: dict[str, kb_core.Assumption], used: frozenset[tuple[str, int | None]]
) -> tuple[tuple[kb_core.Assumption, int | None], ...]:
    """Put the assumptions a file states in the order it declares them.

    Parameters
    ----------
    assumptions : dict
        Core's assumptions, by identifier.
    used : frozenset of (str, int or None)
        The assumptions in use: identifier, and the release that fills the
        declaration when it has one.

    Returns
    -------
    tuple of (Assumption, int or None)
        Each assumption after the ones it depends on; among those that are
        free to come next, by identifier.

    Raises
    ------
    GenerationError
        If one assumption is in use with two releases: the two would need
        two variables of one name.
    """
    releases: dict[str, int | None] = {}
    for iri, release in sorted(used, key=lambda pair: (pair[0], pair[1] or 0)):
        if iri in releases:
            raise GenerationError(
                f"{assumptions[iri].variable} is needed for releases "
                f"{releases[iri]} and {release}; one file states it once")
        releases[iri] = release
    ordered: list[str] = []
    while len(ordered) < len(releases):
        ready = sorted(iri for iri in releases if iri not in ordered and all(
            d in ordered or d not in releases for d in assumptions[iri].depends_on))
        if not ready:
            raise GenerationError("core's assumptions depend on each other in a circle")
        ordered.append(ready[0])
    return tuple((assumptions[iri], releases[iri]) for iri in ordered)


def lean_identifier(study: str) -> str:
    """Turn a study's identifier into one Lean accepts in a name.

    Parameters
    ----------
    study : str
        For example ``"tx2gene-demo"``.

    Returns
    -------
    str
        The identifier with every character other than a letter, a digit or
        an underscore replaced by an underscore.

    Examples
    --------
    >>> lean_identifier("tx2gene-demo")
    'tx2gene_demo'
    """
    return re.sub(r"[^A-Za-z0-9_]", "_", study)


@dataclass(frozen=True)
class Outline:
    """What a record's Lean file is made of, before any text is written.

    Attributes
    ----------
    record : Record
        The record.
    reading : Reading
        The record and its core, indexed.
    claim : nodes.Claim
        The one claim.
    meaning : nodes.Meaning
        The claimed meaning.
    kind : kb_core.MeaningKind
        The claimed meaning's kind.
    definitions : tuple of Definition
        The tables the claim depends on, in the record's order.
    namespace : str
        The Lean namespace of the study's files, for example
        ``"Study.tx2gene_demo"``.
    """

    record: Record
    reading: Reading
    claim: nodes.Claim
    meaning: nodes.Meaning
    kind: kb_core.MeaningKind
    definitions: tuple[Definition, ...]
    namespace: str


def outline(record: Record) -> Outline:
    """Work out which definitions and which goal a record's Lean file holds.

    The generator and the certificate writer both start here, so they agree
    on names.

    Parameters
    ----------
    record : Record
        A run record, read back with ``from_jsonld``.

    Returns
    -------
    Outline
        The claim, its meaning and the definitions it depends on.

    Raises
    ------
    GenerationError
        If the record has no claim or more than one, holds a step with no
        Lean translation, or has two steps of one kind.
    """
    core = kb_core.read_core(record.run.core.rsplit(":", 1)[-1])
    reading = Reading.of(record, core)
    claims = [n for n in record.nodes if isinstance(n, nodes.Claim)]
    if len(claims) != 1:
        raise GenerationError(f"the record has {len(claims)} claims; exactly one is covered")
    (claim,) = claims
    meaning = reading.meanings.get(claim.meaning)
    if meaning is None:
        raise GenerationError("the claim's meaning is not in the record")
    needed = reading.ancestors(claim.table)
    definitions = tuple(reading.build(n.iri) for n in record.nodes
                        if isinstance(n, nodes.Table) and n.iri in needed)
    if len({d.name for d in definitions}) != len(definitions):
        raise GenerationError("two steps of one kind would get the same name")
    return Outline(record, reading, claim, meaning, reading.kind(meaning), definitions,
                   "Study." + lean_identifier(record.run.study))


def generate_lean(record_jsonld: str) -> str:
    """Write the generated Lean file for a run record.

    Lean never sees data: nothing but the record and core go in.

    Parameters
    ----------
    record_jsonld : str
        The text of a run record (``docs/interfaces.md``, section 3).

    Returns
    -------
    str
        The text of ``Study_<id>.lean``: the assumptions, one definition per
        table the claimed output depends on, and one goal for the claim.
        The same record always gives the same text, byte for byte (spec P12).

    Raises
    ------
    epiform.engine.record.RecordError
        If the text is not a record, or was altered.
    GenerationError
        If the record has no claim or more than one, or holds a step with no
        Lean translation.
    """
    plan = outline(from_jsonld(record_jsonld))
    record, builder, claim, definitions = plan.record, plan.reading, plan.claim, plan.definitions
    output = builder.build(claim.table)
    goal_meaning, goal_kind = plan.meaning, plan.kind
    used = frozenset().union(
        *(d.assumes for d in definitions),
        builder.assumed(goal_kind.lean_assumes, goal_meaning.release))
    declared = declaration_order(builder.assumptions, used)

    name = lean_identifier(record.run.study)
    modules = sorted({a.lean_module for a, _ in declared if a.lean_module is not None})
    words = " ".join(_fill(a.words, r or 0) for a, r in declared if a.words is not None)

    def signature(d: Definition) -> str:
        return " ".join(f"({h.name} : {h.lean_type})" for h in d.hypotheses)

    def definition(d: Definition) -> str:
        comment = "\n".join((f"/-- `{d.table}`", *d.comment))
        return f"{comment} -/\ndef {d.name} {signature(d)} :=\n  {d.body}\n"

    used_output = builder.use(output)
    lines = [
        *(f"import {m}" for m in modules),
        "",
        "/-!",
        f"# Study `{record.run.study}`: generated file",
        "",
        "GENERATED by `epiform generate`. Do not edit; edits are overwritten.",
        "",
        f"* run:  `{record.run.iri}`",
        f"* core: `{record.run.core}`",
        "",
        "Each definition below is one table of the run record, named by its node ID.",
        "Lean works out every type; this file holds no proofs. The proofs of the goals",
        f"are in `Study_{name}_Proof.lean`.",
        "-/",
        "",
        f"namespace Study.{name}",
        "",
        "open Epiform",
        "",
        "noncomputable section",
        "",
        "/-! ## Assumptions",
        "",
        textwrap.fill(words + " -/", WIDTH),
        "",
        *(f"variable {_fill(a.binder, r or 0)}" for a, r in declared),
        "",
        "/-! ## Loaded files",
        "",
        "The type of each loaded file is its load guarantee. -/",
        "",
        "\n".join(definition(d) for d in definitions if d.loaded),
        "/-! ## Operations -/",
        "",
        "\n".join(definition(d) for d in definitions if not d.loaded),
        "/-! ## Goals -/",
        "",
        f"/-- `{claim.iri}`",
        f"The user claims `{claim.table}` is `{goal_kind.name}`, "
        f"release {goal_meaning.release}. -/",
        f"def Goal_claim {signature(output)} : Prop :=",
        f"  Agrees {used_output}.dom {used_output}.den",
        f"    ({_fill(goal_kind.lean_name, goal_meaning.release)})",
        "",
        "end",
        "",
        f"end Study.{name}",
    ]
    return "\n".join(lines) + "\n"
