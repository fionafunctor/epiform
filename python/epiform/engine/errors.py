"""Errors Epiform raises to the notebook user."""


class UnversionedIdError(Exception):
    """A column declared to hold versioned IDs has values without a version (spec P8)."""
