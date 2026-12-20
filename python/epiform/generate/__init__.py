"""Generation of Lean files from a run record."""


def generate_lean(record_jsonld: str) -> str:
    """Return the generated Lean file for a run record.

    ``record_jsonld`` is the text of a run record (``docs/interfaces.md``,
    section 3). The result is the text of ``Study_<id>.lean`` (section 6).
    The same record always gives the same text, byte for byte (spec P12).
    Lean never sees data: nothing but the record goes in.
    """
    raise NotImplementedError
