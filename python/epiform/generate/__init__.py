"""Generation of Lean files from a run record."""


def generate_lean(record_jsonld: str) -> str:
    """Write the generated Lean file for a run record.

    Lean never sees data: nothing but the record goes in.

    Parameters
    ----------
    record_jsonld : str
        The text of a run record (``docs/interfaces.md``, section 3).

    Returns
    -------
    str
        The text of ``Study_<id>.lean`` (``docs/interfaces.md``, section 6).
        The same record always gives the same text, byte for byte (spec P12).
    """
    raise NotImplementedError
