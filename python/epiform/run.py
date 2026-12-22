"""Starting a run, and loading files into it: what a notebook or script calls.

A thin facade. `start` gives a `Run`; its loading methods give frames that
remember their run, so every later step is recorded in the same place.
"""

from pathlib import Path

from epiform.engine import session
from epiform.engine.recorder import Recorder
from epiform.kinds.frame import loaders
from epiform.kinds.frame.facade import Frame
from epiform.kinds.frame.meaning import DfMeaning


class Run:
    """A recorded run, returned by `start`.

    Parameters
    ----------
    recorder : Recorder
        The holder of the run's session.

    Examples
    --------
    In a notebook, from the study folder::

        run = ef.start(study="tx2gene-demo", core="v1", name="a1-good")
        quant = run.load_parquet("data/quant.parquet", meaning=ef.DfMeaning(...))
        ...
        run.finish()

    The record is the file ``staging/a1-good.jsonld`` in the study folder.
    Until ``run.finish()`` it is named ``a1-good.jsonld.unfinished``. A
    finished record is never overwritten by a later run.
    """

    def __init__(self, recorder: Recorder) -> None:
        self._recorder = recorder

    @property
    def study(self) -> str:
        """The study's identifier, for example ``"tx2gene-demo"``."""
        return self._recorder.session.run.study

    @property
    def name(self) -> str:
        """The run's name: the one given, or the one drawn."""
        return self._recorder.session.run.name

    @property
    def session(self) -> session.Session:
        """The run's session as it stands now: its run node and ledger."""
        return self._recorder.session

    def finish(self) -> None:
        """End the run: its record is marked finished and takes nothing more.

        Raises
        ------
        epiform.engine.errors.RunFinishedError
            If the run has already finished.
        """
        self._recorder.finish()

    def load_gtf(
        self,
        path: str | Path,
        features: list[str] | None = None,
        keep_cols: list[str] | None = None,
    ) -> Frame:
        """Load rows of a GENCODE annotation file into the run.

        The file is identified by its checksum. Its release, and what the
        loaded table means, come from core and not from the file's name.

        Parameters
        ----------
        path : str or Path
            A gzip-compressed GTF file, for example
            ``"data/gencode.v38.annotation.gtf.gz"``.
        features : list of str, optional
            The feature kinds to keep. Only ``["transcript"]`` is covered.
        keep_cols : list of str, optional
            The attributes to keep as columns, in order. Only
            ``["transcript_id", "gene_id"]`` is covered.

        Returns
        -------
        Frame
            One row per kept GTF row, with ``keep_cols`` as its columns.

        Raises
        ------
        epiform.engine.errors.UnidentifiedFileError
            If the file's checksum matches no dataset core trusts.
        epiform.engine.errors.UncoveredLoadError
            If core gives no meaning for this combination of arguments.
        """
        return Frame.recorded(
            loaders.load_gtf(self._recorder.session, path, features, keep_cols), self._recorder)

    def load_parquet(self, path: str | Path, meaning: DfMeaning) -> Frame:
        """Load a parquet file into the run and attach a declared meaning.

        The meaning is checked against the data, in this order, and the
        first failure is raised: versioned IDs carry a version; IDs belong
        to the set core names for the kind and release; no key appears
        twice; and, when ``complete`` is claimed, no key combination is
        missing. Nothing is recorded when a check fails.

        Parameters
        ----------
        path : str or Path
            A parquet file, for example ``"data/quant.parquet"``.
        meaning : DfMeaning
            What the table means: its kind, release, roles and completeness.

        Returns
        -------
        Frame
            The table, with the meaning and the checks that passed recorded.

        Raises
        ------
        epiform.engine.errors.MeaningError
            If core has no such kind, the roles are not the kind's roles, or
            core has no ID set for the release.
        epiform.engine.errors.TableCheckError
            If a check fails: one of `UnversionedIdError`, `UnknownIdError`,
            `DuplicateKeyError`, `IncompleteTableError`. Each carries the
            columns and a count.
        epiform.engine.errors.TrustedFileError
            If a trusted file needed to read an ID set is absent or changed.
        """
        return Frame.recorded(
            loaders.load_parquet(self._recorder.session, path, meaning), self._recorder)


def start(
    study: str, core: str, name: str | None = None, overwrite_unfinished: bool = True
) -> Run:
    """Start a recorded run in the current folder, which is the study folder.

    Parameters
    ----------
    study : str
        The study's identifier, for example ``"tx2gene-demo"``.
    core : str
        The core release to pin, for example ``"v1"``.
    name : str, optional
        A name for the run, for example ``"a1-good"``. Left out, a name such
        as ``"flying-zebra"`` is drawn.
    overwrite_unfinished : bool, default True
        Whether ``name`` may be reused when its earlier run did not finish.
        The unfinished record (``staging/<name>.jsonld.unfinished``) is then
        replaced. A finished record is never replaced.

    Returns
    -------
    Run
        The run. Files are loaded through it.

    Raises
    ------
    FileExistsError
        If ``name`` was given and already has a finished record in the
        study, or an unfinished one while ``overwrite_unfinished`` is false.
    """
    return Run(Recorder(session.begin(study, core, name, Path.cwd(), overwrite_unfinished)))
