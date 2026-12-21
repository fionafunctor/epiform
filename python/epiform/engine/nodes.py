"""The nodes of a run record, as immutable values.

One class per node type of ``docs/interfaces.md``, section 3. Each node knows
its own identifier (``iri``). For a content-addressed node the identifier is
computed from the node's fields, so the two cannot disagree.
"""

from dataclasses import dataclass

from epiform.engine import ids
from epiform.engine.ids import CanonicalJson


@dataclass(frozen=True)
class Software:
    """A software version a run used.

    Attributes
    ----------
    name : str
        The package name, for example ``"polars"``.
    version : str
        Its version, for example ``"2.2.0"``.
    """

    name: str
    version: str

    @property
    def iri(self) -> str:
        """The identifier, for example ``"urn:epiform:software:polars:2.2.0"``."""
        return ids.software_iri(self.name, self.version)


@dataclass(frozen=True)
class Run:
    """One run of a notebook.

    Attributes
    ----------
    study : str
        The study's identifier, for example ``"tx2gene-demo"``.
    name : str
        The run's name within the study, for example ``"a1-good"``.
    core : str
        The identifier of the pinned core release, for example
        ``"urn:epiform:core:v1"``.
    status : str
        ``"finished"`` once the run has ended normally. A run with any other
        status is unfinished and is never integrated.
    software : tuple of Software
        Epiform and Polars, with their versions.
    """

    study: str
    name: str
    core: str
    status: str
    software: tuple[Software, ...]

    @property
    def iri(self) -> str:
        """The identifier, for example ``"urn:epiform:run:tx2gene-demo:a1-good"``."""
        return ids.run_iri(self.study, self.name)


@dataclass(frozen=True)
class File:
    """A file as it was read.

    There is no path: local paths never enter a record.

    Attributes
    ----------
    file_name : str
        The file's name without its folder, for example ``"quant.parquet"``.
    sha256 : str
        The SHA-256 of its bytes, as 64 lowercase hex digits.
    size_bytes : int
        Its size.
    identified_as : str or None
        The identifier of the core dataset the file was identified as, for
        example ``"urn:epiform:core:v1:dataset:gencode-38-annotation-gtf"``.
        ``None`` for a file core does not know.
    identification_tier : str or None
        How it was identified, for example ``"exact-checksum"``. ``None``
        together with `identified_as`.
    """

    file_name: str
    sha256: str
    size_bytes: int
    identified_as: str | None = None
    identification_tier: str | None = None

    @property
    def iri(self) -> str:
        """The identifier, ``"urn:epiform:file:sha256:<sha256>"``."""
        return ids.file_iri(self.sha256)


@dataclass(frozen=True)
class Meaning:
    """What a table means, as declared.

    Attributes
    ----------
    kind : str
        The predefined meaning, for example ``"TxQuant"``.
    release : int
        The release its IDs belong to, for example ``38``.
    roles : tuple of (str, str)
        Role name and column name, in the order the user wrote them, for
        example ``(("sample", "sample"), ("transcript", "tx_id"),
        ("value", "tpm"))``. The order does not affect the identifier.
    complete : bool or None
        The completeness claim; ``None`` when nothing was claimed.
    """

    kind: str
    release: int
    roles: tuple[tuple[str, str], ...]
    complete: bool | None = None

    @property
    def iri(self) -> str:
        """The identifier, ``"urn:epiform:meaning:<hash>"``."""
        return ids.meaning_iri(self.kind, self.release, dict(self.roles), self.complete)


@dataclass(frozen=True)
class Operation:
    """One recorded step: a load, a join or a group-by.

    Attributes
    ----------
    in_run : str
        The identifier of the run the step was recorded in. Not hashed: the
        same step has the same identifier in every run.
    op : str
        The operation in Epiform's vocabulary, for example ``"join"``.
    params : CanonicalJson
        The reduced form of the call's arguments. For the join of case A1:
        ``{"how":"left","left_on":["tx_id"],"right_on":["transcript_id"]}``.
    inputs : tuple of (str, str)
        What the step read: a role and an identifier. A load has
        ``(("file", "urn:epiform:file:sha256:..."),)``; a join has
        ``(("left", "urn:epiform:table:..."), ("right", "urn:epiform:table:..."))``;
        any other step has ``(("table", "urn:epiform:table:..."),)``.
    meaning : str or None
        For a load, the identifier of the meaning attached to the loaded
        table. ``None`` for every other step.
    polars_expr : CanonicalJson or None
        Polars' own serialized expression tree, for a step that has one.
        Kept for auditing; never hashed.
    """

    in_run: str
    op: str
    params: CanonicalJson
    inputs: tuple[tuple[str, str], ...]
    meaning: str | None = None
    polars_expr: CanonicalJson | None = None

    @property
    def hash(self) -> str:
        """The step's fingerprint: 64 lowercase hex digits.

        See Also
        --------
        epiform.engine.ids.operation_hash
        """
        return ids.operation_hash(self.op, self.params, dict(self.inputs), self.meaning)

    @property
    def iri(self) -> str:
        """The identifier, ``"urn:epiform:op:<hash>"``."""
        return ids.operation_iri(self.hash)


@dataclass(frozen=True)
class Column:
    """A column of a table.

    Attributes
    ----------
    name : str
        The column's name, for example ``"tx_id"``.
    dtype : str
        Its Polars type as text, for example ``"String"`` or ``"Float64"``.
    """

    name: str
    dtype: str


@dataclass(frozen=True)
class Table:
    """The table a step made. It holds no data.

    Attributes
    ----------
    operation_hash : str
        The fingerprint of the step that made the table. The table has no
        fingerprint of its own.
    columns : tuple of Column
        The columns, in order.
    meaning : str or None
        The identifier of the table's meaning, when it has one (a loaded
        table).
    meaning_source : str or None
        ``"user-declared"`` or ``"knowledge-base"``; ``None`` together with
        `meaning`.
    """

    operation_hash: str
    columns: tuple[Column, ...]
    meaning: str | None = None
    meaning_source: str | None = None

    @property
    def iri(self) -> str:
        """The identifier, ``"urn:epiform:table:<operation_hash>"``."""
        return ids.table_iri(self.operation_hash)


@dataclass(frozen=True)
class Check:
    """A check made on the data at run time, and what it found.

    Attributes
    ----------
    about : str
        The identifier of the step the check was made on.
    spec_property : str
        The spec property the check serves, for example ``"P3"``.
    check : str
        The check's name, for example ``"ids-in-declared-set"``.
    result : str
        ``"pass"`` or ``"fail"``. Not hashed.
    count : int
        The number of offending values; ``0`` for a pass. Not hashed.
    params : CanonicalJson
        The check's settings, for example ``{"column":"tx_id"}``.
    """

    about: str
    spec_property: str
    check: str
    result: str
    count: int
    params: CanonicalJson = ids.EMPTY_OBJECT

    @property
    def iri(self) -> str:
        """The identifier, ``"urn:epiform:check:<hash>"``."""
        return ids.check_iri(self.about, self.check, self.params)


@dataclass(frozen=True)
class Claim:
    """The user's statement that an output table has a meaning.

    Attributes
    ----------
    in_run : str
        The identifier of the run the claim was made in. Not hashed.
    table : str
        The identifier of the claimed table.
    meaning : str
        The identifier of the claimed meaning.
    """

    in_run: str
    table: str
    meaning: str

    @property
    def iri(self) -> str:
        """The identifier, ``"urn:epiform:claim:<hash>"``."""
        return ids.claim_iri(self.table, self.meaning)


type Node = Run | File | Meaning | Operation | Table | Check | Claim
"""Any node of a run record."""
