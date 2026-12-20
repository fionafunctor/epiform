"""The knowledge base: what core records about datasets, ID systems and meanings."""

from pathlib import Path


class SourceValidationError(Exception):
    """A file offered as a trusted source lacks a property core relies on."""

    def __init__(self, failed: str, count: int) -> None:
        super().__init__(f"{failed}: {count} offending transcript IDs")
        self.failed = failed
        self.count = count


def validate_gtf_source(path: Path) -> int:
    """Check a GENCODE GTF before it is added to core as a trusted source.

    Checked in this order: every transcript ID carries a version
    (``"ids-carry-version"``), has one gene (``"one-gene-per-transcript"``)
    and is on one row (``"unique-transcript-ids"``). Returns the number of
    transcript IDs. Raises ``SourceValidationError`` naming the first
    property that fails.
    """
    raise NotImplementedError
