"""The nodes of a run record, as immutable values (docs/interfaces.md, section 3).

Each node knows its own IRI. For content-addressed nodes the IRI is computed
from the node's content, so it cannot disagree with it.
"""

from dataclasses import dataclass

from epiform.engine import ids
from epiform.engine.ids import CanonicalJson


@dataclass(frozen=True)
class Software:
    name: str
    version: str

    @property
    def iri(self) -> str:
        return ids.software_iri(self.name, self.version)


@dataclass(frozen=True)
class Run:
    study: str
    name: str
    core: str
    status: str
    software: tuple[Software, ...]

    @property
    def iri(self) -> str:
        return ids.run_iri(self.study, self.name)


@dataclass(frozen=True)
class File:
    """A file as it was read. No path: local paths never enter a record."""

    file_name: str
    sha256: str
    size_bytes: int
    identified_as: str | None = None
    identification_tier: str | None = None

    @property
    def iri(self) -> str:
        return ids.file_iri(self.sha256)


@dataclass(frozen=True)
class Meaning:
    kind: str
    release: int
    roles: tuple[tuple[str, str], ...]
    """Role name and column name, in the order the user wrote them."""
    complete: bool | None = None

    @property
    def iri(self) -> str:
        return ids.meaning_iri(self.kind, self.release, dict(self.roles), self.complete)


@dataclass(frozen=True)
class Operation:
    in_run: str
    op: str
    params: CanonicalJson
    inputs: tuple[tuple[str, str], ...]
    """Role (``file``, ``left``, ``right`` or ``table``) and the input's IRI."""
    meaning: str | None = None
    """For a load: the IRI of the meaning attached to its output."""
    polars_expr: CanonicalJson | None = None
    """Polars' own expression tree. Kept for auditing; never hashed."""

    @property
    def hash(self) -> str:
        return ids.operation_hash(self.op, self.params, dict(self.inputs), self.meaning)

    @property
    def iri(self) -> str:
        return ids.operation_iri(self.hash)


@dataclass(frozen=True)
class Column:
    name: str
    dtype: str


@dataclass(frozen=True)
class Table:
    operation_hash: str
    columns: tuple[Column, ...]
    meaning: str | None = None
    meaning_source: str | None = None

    @property
    def iri(self) -> str:
        return ids.table_iri(self.operation_hash)


@dataclass(frozen=True)
class Check:
    about: str
    """The IRI of the operation the check was made on."""
    spec_property: str
    """The spec property the check serves, such as ``P3``."""
    check: str
    result: str
    count: int
    params: CanonicalJson = ids.EMPTY_OBJECT

    @property
    def iri(self) -> str:
        return ids.check_iri(self.about, self.check, self.params)


@dataclass(frozen=True)
class Claim:
    in_run: str
    table: str
    meaning: str

    @property
    def iri(self) -> str:
        return ids.claim_iri(self.table, self.meaning)


type Node = Run | File | Meaning | Operation | Table | Check | Claim
