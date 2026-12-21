"""Content-addressed identifiers.

An identifier is the SHA-256 of a canonical JSON text, so the same step on the
same inputs has the same identifier in every run. Nothing about where a call
sits in the notebook (cell, line, variable name) enters a hash.

The rules are stated in ``docs/interfaces.md``, sections 1 and 2.
"""

import hashlib
import json
from collections.abc import Mapping, Sequence
from typing import NewType

type Json = str | int | bool | None | Sequence[Json] | Mapping[str, Json]
"""A JSON value without floats: a float has no single canonical spelling."""

CanonicalJson = NewType("CanonicalJson", str)
"""A JSON value held as its canonical text.

The text is immutable, and two values are equal exactly when their texts are.
"""

EMPTY_OBJECT = CanonicalJson("{}")
"""The canonical text of ``{}``: the parameters of a step that has none."""


def canonical(value: Json) -> CanonicalJson:
    """Write a JSON value as its canonical text.

    Keys are sorted, there is no whitespace, and non-ASCII characters are
    written as themselves.

    Parameters
    ----------
    value : Json
        Any JSON value without floats.

    Returns
    -------
    CanonicalJson
        The canonical text.

    Examples
    --------
    >>> canonical({"how": "left", "by": ["sample", "gene_id"]})
    '{"by":["sample","gene_id"],"how":"left"}'
    """
    return CanonicalJson(
        json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    )


def digest(value: Json) -> str:
    """Fingerprint a JSON value.

    Parameters
    ----------
    value : Json
        Any JSON value without floats.

    Returns
    -------
    str
        The SHA-256, as 64 lowercase hex digits, of the canonical text
        encoded as UTF-8.

    Examples
    --------
    >>> digest({"b": 1, "a": 2}) == digest({"a": 2, "b": 1})
    True
    """
    return hashlib.sha256(canonical(value).encode("utf-8")).hexdigest()


def _parsed(text: CanonicalJson) -> Json:
    value: Json = json.loads(text)
    return value


def run_iri(study: str, name: str) -> str:
    """Name a run. A run is named, not fingerprinted.

    Parameters
    ----------
    study : str
        The study's identifier, for example ``"tx2gene-demo"``.
    name : str
        The run's name within the study, for example ``"a1-good"``.

    Returns
    -------
    str
        For the examples above, ``"urn:epiform:run:tx2gene-demo:a1-good"``.
    """
    return f"urn:epiform:run:{study}:{name}"


def file_iri(sha256: str) -> str:
    """Name a file by its contents.

    Parameters
    ----------
    sha256 : str
        The SHA-256 of the file's bytes, as 64 lowercase hex digits.

    Returns
    -------
    str
        ``"urn:epiform:file:sha256:<sha256>"``.
    """
    return f"urn:epiform:file:sha256:{sha256}"


def software_iri(name: str, version: str) -> str:
    """Name a software version.

    Parameters
    ----------
    name : str
        The package name, for example ``"polars"``.
    version : str
        Its version, for example ``"2.2.0"``.

    Returns
    -------
    str
        For the examples above, ``"urn:epiform:software:polars:2.2.0"``.
    """
    return f"urn:epiform:software:{name}:{version}"


def operation_iri(operation_hash: str) -> str:
    """Name an operation by its hash.

    Parameters
    ----------
    operation_hash : str
        The result of `operation_hash`.

    Returns
    -------
    str
        ``"urn:epiform:op:<operation_hash>"``.
    """
    return f"urn:epiform:op:{operation_hash}"


def table_iri(operation_hash: str) -> str:
    """Name the table an operation made.

    A table has no hash of its own. It takes the hash of the operation that
    made it, so the table's name stands for everything that led to it.

    Parameters
    ----------
    operation_hash : str
        The hash of the operation that made the table.

    Returns
    -------
    str
        ``"urn:epiform:table:<operation_hash>"``.
    """
    return f"urn:epiform:table:{operation_hash}"


def meaning_iri(
    kind: str, release: int, roles: Mapping[str, str], complete: bool | None
) -> str:
    """Name a declared meaning by its content.

    Parameters
    ----------
    kind : str
        The predefined meaning, for example ``"TxQuant"``.
    release : int
        The release its IDs belong to, for example ``38``.
    roles : Mapping[str, str]
        Role name to column name, for example
        ``{"sample": "sample", "transcript": "tx_id", "value": "tpm"}``.
    complete : bool or None
        The completeness claim. ``None`` when nothing was claimed; it is then
        left out of the hashed object.

    Returns
    -------
    str
        ``"urn:epiform:meaning:<hash>"``.
    """
    hashed: dict[str, Json] = {"kind": kind, "release": release, "roles": roles}
    if complete is not None:
        hashed["complete"] = complete
    return f"urn:epiform:meaning:{digest(hashed)}"


def operation_hash(
    op: str, params: CanonicalJson, inputs: Mapping[str, str], meaning: str | None
) -> str:
    """Fingerprint an operation: what was done, how, and to what.

    Each input is named by an identifier that is itself a fingerprint, so the
    result covers the operation's whole history back to the file checksums.

    Parameters
    ----------
    op : str
        The operation in Epiform's vocabulary: ``"load_gtf"``,
        ``"load_parquet"``, ``"join"`` or ``"group_by_agg"``.
    params : CanonicalJson
        The reduced form of the call's arguments, never Polars' own
        expression tree. For the join of case A1:
        ``{"how":"left","left_on":["tx_id"],"right_on":["transcript_id"]}``.
    inputs : Mapping[str, str]
        What the operation read: a role mapped to an identifier. A load has
        ``{"file": "urn:epiform:file:sha256:..."}``. A join has
        ``{"left": "urn:epiform:table:...", "right": "urn:epiform:table:..."}``,
        so swapping the two sides changes the hash. Any other operation has
        ``{"table": "urn:epiform:table:..."}``.
    meaning : str or None
        For a load, the identifier of the meaning attached to the loaded
        table (``"urn:epiform:meaning:..."``), whether the user declared it
        or the knowledge base supplied it: the same file loaded with another
        meaning is another node. ``None`` for every other operation; it is
        then left out of the hashed object.

    Returns
    -------
    str
        64 lowercase hex digits.
    """
    hashed: dict[str, Json] = {"op": op, "params": _parsed(params), "inputs": inputs}
    if meaning is not None:
        hashed["meaning"] = meaning
    return digest(hashed)


def check_iri(about: str, check: str, params: CanonicalJson) -> str:
    """Name a run-time check.

    The result of the check is not hashed. The same check on the same
    operation therefore has one name, whatever it found.

    Parameters
    ----------
    about : str
        The identifier of the operation the check was made on
        (``"urn:epiform:op:..."``).
    check : str
        The check's name, for example ``"ids-carry-version"``.
    params : CanonicalJson
        The check's settings, for example ``{"column":"tx_id"}``, or
        `EMPTY_OBJECT`.

    Returns
    -------
    str
        ``"urn:epiform:check:<hash>"``.
    """
    hashed: dict[str, Json] = {"about": about, "check": check, "params": _parsed(params)}
    return f"urn:epiform:check:{digest(hashed)}"


def claim_iri(table: str, meaning: str) -> str:
    """Name a user's claim that a table has a meaning.

    Parameters
    ----------
    table : str
        The identifier of the claimed table (``"urn:epiform:table:..."``).
    meaning : str
        The identifier of the claimed meaning (``"urn:epiform:meaning:..."``).

    Returns
    -------
    str
        ``"urn:epiform:claim:<hash>"``.
    """
    return f"urn:epiform:claim:{digest({'table': table, 'meaning': meaning})}"
