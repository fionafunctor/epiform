"""The knowledge base: what core records about datasets, ID systems and meanings."""

from pathlib import Path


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
    raise NotImplementedError
