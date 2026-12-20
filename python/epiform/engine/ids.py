"""Content-addressed identifiers (docs/interfaces.md, sections 1 and 2).

An ID is the SHA-256 of a canonical JSON text, so the same step on the same
inputs has the same ID in every run. Nothing about where a call sits in the
notebook enters a hash.
"""

import hashlib
import json
from collections.abc import Mapping, Sequence
from typing import NewType

type Json = str | int | bool | None | Sequence[Json] | Mapping[str, Json]
"""A JSON value without floats: a float has no single canonical spelling."""

CanonicalJson = NewType("CanonicalJson", str)
"""A JSON value as its canonical text. Immutable, and equal texts mean equal values."""

EMPTY_OBJECT = CanonicalJson("{}")


def canonical(value: Json) -> CanonicalJson:
    """Keys sorted, no whitespace, non-ASCII characters written as themselves."""
    return CanonicalJson(
        json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    )


def digest(value: Json) -> str:
    """SHA-256, in lowercase hex, of the canonical text encoded as UTF-8."""
    return hashlib.sha256(canonical(value).encode("utf-8")).hexdigest()


def _parsed(text: CanonicalJson) -> Json:
    value: Json = json.loads(text)
    return value


def run_iri(study: str, name: str) -> str:
    return f"urn:epiform:run:{study}:{name}"


def file_iri(sha256: str) -> str:
    return f"urn:epiform:file:sha256:{sha256}"


def software_iri(name: str, version: str) -> str:
    return f"urn:epiform:software:{name}:{version}"


def operation_iri(operation_hash: str) -> str:
    return f"urn:epiform:op:{operation_hash}"


def table_iri(operation_hash: str) -> str:
    """A table has no hash of its own; it takes its operation's."""
    return f"urn:epiform:table:{operation_hash}"


def meaning_iri(
    kind: str, release: int, roles: Mapping[str, str], complete: bool | None
) -> str:
    hashed: dict[str, Json] = {"kind": kind, "release": release, "roles": roles}
    if complete is not None:
        hashed["complete"] = complete
    return f"urn:epiform:meaning:{digest(hashed)}"


def operation_hash(
    op: str, params: CanonicalJson, inputs: Mapping[str, str], meaning: str | None
) -> str:
    """Hash of an operation.

    ``params`` is the reduced form only, never Polars' own expression tree.
    ``inputs`` maps a role to an IRI. ``meaning`` is the IRI of the meaning
    attached to the output of a load, and ``None`` for any other operation.
    """
    hashed: dict[str, Json] = {"op": op, "params": _parsed(params), "inputs": inputs}
    if meaning is not None:
        hashed["meaning"] = meaning
    return digest(hashed)


def check_iri(about: str, check: str, params: CanonicalJson) -> str:
    """``about`` is the IRI of the operation the check was made on."""
    hashed: dict[str, Json] = {"about": about, "check": check, "params": _parsed(params)}
    return f"urn:epiform:check:{digest(hashed)}"


def claim_iri(table: str, meaning: str) -> str:
    return f"urn:epiform:claim:{digest({'table': table, 'meaning': meaning})}"
