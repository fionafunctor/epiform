"""Reading GENCODE annotation files and validating them as trusted sources.

A canonical file's properties are checked once, when it is added to core.
Afterwards a file with the same checksum is known to have them.
"""

import gzip
import hashlib
import re
from collections import Counter
from collections.abc import Iterator
from pathlib import Path

VERSIONED_PATTERN = r"^[^.]+\.\d+(_PAR_Y)?$"
"""What a versioned Ensembl-style ID looks like, as a regular expression."""

_VERSIONED = re.compile(VERSIONED_PATTERN)


class SourceValidationError(Exception):
    """A file offered as a trusted source lacks a property core relies on.

    Parameters
    ----------
    failed : str
        The property that failed: ``"ids-carry-version"``,
        ``"one-gene-per-transcript"`` or ``"unique-transcript-ids"``.
    count : int
        The number of offending transcript IDs.

    Attributes
    ----------
    failed : str
    count : int
    """

    def __init__(self, failed: str, count: int) -> None:
        super().__init__(f"{failed}: {count} offending transcript IDs")
        self.failed = failed
        self.count = count


def transcript_rows(path: Path) -> Iterator[tuple[str, str]]:
    """Read the transcript rows of a GTF file.

    Parameters
    ----------
    path : Path
        A gzip-compressed GTF file.

    Yields
    ------
    tuple of (str, str)
        For each row whose feature is ``transcript``, its transcript ID and
        its gene ID, for example
        ``("ENST00000456328.2", "ENSG00000223972.5")``, in file order.
    """
    for transcript, gene in feature_attributes(path, ("transcript",), ("transcript_id", "gene_id")):
        yield transcript, gene


def feature_attributes(
    path: Path, features: tuple[str, ...], attributes: tuple[str, ...]
) -> Iterator[tuple[str, ...]]:
    """Read some attributes from the rows of some features of a GTF file.

    Parameters
    ----------
    path : Path
        A gzip-compressed GTF file.
    features : tuple of str
        The features whose rows are read, for example ``("transcript",)``.
    attributes : tuple of str
        The attributes to read, for example ``("transcript_id", "gene_id")``.

    Yields
    ------
    tuple of str
        For each such row that has all the attributes, their values in the
        order asked for, in file order.
    """
    wanted = tuple(re.compile(rf'{re.escape(a)} "([^"]+)"') for a in attributes)
    with gzip.open(path, "rt", encoding="utf-8") as lines:
        for line in lines:
            if line.startswith("#"):
                continue
            fields = line.split("\t", 8)
            if len(fields) < 9 or fields[2] not in features:
                continue
            found = tuple(w.search(fields[8]) for w in wanted)
            if all(found):
                yield tuple(f.group(1) for f in found if f)


def has_version(identifier: str) -> bool:
    """Say whether an Ensembl-style ID carries a version.

    Parameters
    ----------
    identifier : str
        An ID such as ``"ENST00000456328.2"``.

    Returns
    -------
    bool
        ``True`` when the ID ends in a dot and digits, optionally followed
        by GENCODE's ``_PAR_Y`` marker.

    Examples
    --------
    >>> has_version("ENST00000456328.2"), has_version("ENST00000456328")
    (True, False)
    >>> has_version("ENST00000431238.7_PAR_Y")
    True
    """
    return _VERSIONED.match(identifier) is not None


def fingerprint(identifiers: frozenset[str]) -> str:
    """Fingerprint a set of IDs.

    Parameters
    ----------
    identifiers : frozenset of str
        The IDs.

    Returns
    -------
    str
        The SHA-256, as 64 lowercase hex digits, of the IDs sorted and
        joined by newlines, encoded as UTF-8.
    """
    return hashlib.sha256("\n".join(sorted(identifiers)).encode("utf-8")).hexdigest()


def validate_gtf_source(path: Path) -> int:
    """Check a GENCODE GTF before it is added to core as a trusted source.

    The properties are checked in this order: every transcript ID carries a
    version, has one gene, and is on one row.

    Parameters
    ----------
    path : Path
        The GTF file, gzip-compressed.

    Returns
    -------
    int
        The number of transcript IDs.

    Raises
    ------
    SourceValidationError
        Naming the first property that fails.
    """
    rows = tuple(transcript_rows(path))
    identifiers = frozenset(t for t, _ in rows)

    unversioned = sum(1 for t in identifiers if not has_version(t))
    if unversioned:
        raise SourceValidationError("ids-carry-version", unversioned)

    genes_of = Counter(t for t, _ in frozenset(rows))
    several_genes = sum(1 for n in genes_of.values() if n > 1)
    if several_genes:
        raise SourceValidationError("one-gene-per-transcript", several_genes)

    repeated = sum(1 for n in Counter(t for t, _ in rows).values() if n > 1)
    if repeated:
        raise SourceValidationError("unique-transcript-ids", repeated)

    return len(identifiers)
