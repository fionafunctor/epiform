"""Starting a run, and loading files into it: what a notebook or script calls.

A thin facade. `start` gives a `Run`; its loading methods give frames that
remember their run, so every later step is recorded in the same place.
"""

import sys
from datetime import UTC, datetime
from pathlib import Path

from epiform.engine import session
from epiform.engine.places import caller_place, places_json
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
    script : str, optional
        The text of the script that started the run, to be kept with the
        run when it finishes. Default: none is kept.
    script_file : str, optional
        That script's path as Python knows it, for example
        ``"/home/jane/study/scripts/a1_good.py"``. Calls made from it are
        the ones whose places are kept in ``positions.json``.

    Examples
    --------
    In a notebook, from the study folder::

        run = ef.start(study="tx2gene-demo", core="v1", name="a1-good")
        quant = run.load_parquet("data/quant.parquet", meaning=ef.DfMeaning(...))
        ...
        run.finish()

    The record is the file ``runs/a1-good/record.jsonld`` in the study folder.
    Until ``run.finish()`` it is named with the start time, for example
    ``record.20261222T065526123456Z.jsonld.unfinished``; a run that stops
    early leaves that file, and it is kept until deleted by hand. A finished
    record is never overwritten by a later run.

    When the run was started from a script file, ``run.finish()`` also keeps
    a copy of that script, as it was when the run started, beside the record
    as ``runs/a1-good/script.py``.
    """

    def __init__(self, recorder: Recorder, script: str | None = None,
                 script_file: str | None = None) -> None:
        self._recorder = recorder
        self._script = script
        self._script_file = script_file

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

        Prints one line naming the record file, for example
        ``wrote runs/a1-good/record.jsonld``, with the path as it reads from the
        folder the script was started in, and one line naming the next
        command, ``epiform generate <run>``. Before them, when the run was
        started from a script file, it keeps a copy of the script in the run
        folder and prints ``kept a copy of the script as
        runs/a1-good/script.py``, and writes beside it ``positions.json``:
        where in that script each recorded step was called from.

        Raises
        ------
        epiform.engine.errors.RunFinishedError
            If the run has already finished.
        """
        self._recorder.finish()
        ended = self._recorder.session
        here = Path.cwd()

        def shown(path: Path) -> Path:
            return path.relative_to(here) if path.is_relative_to(here) else path

        if self._script is not None:
            copy = session.run_folder(ended.study_dir, ended.run.name) / "script.py"
            copy.write_text(self._script, encoding="utf-8")
            print(f"kept a copy of the script as {shown(copy)}")
            if self._script_file is not None:
                (copy.parent / "positions.json").write_text(
                    places_json(self._recorder.places, self._script_file, self._script) + "\n",
                    encoding="utf-8")
        print(f"wrote {shown(session.record_path(ended.study_dir, ended.run.name))}")
        print(f"Next: `epiform generate {ended.run.name}` writes a Lean file from this record.")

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
            loaders.load_gtf(self._recorder.session, path, features, keep_cols), self._recorder,
            caller_place())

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
            loaders.load_parquet(self._recorder.session, path, meaning), self._recorder,
            caller_place())


def start(study: str, core: str, name: str | None = None) -> Run:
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

    Returns
    -------
    Run
        The run. Files are loaded through it. If the call was made from a
        file (a script, and not a notebook cell or a prompt), the file's text
        is read now and kept with the run when it finishes.

    Raises
    ------
    FileExistsError
        If ``name`` was given and already has a finished record in the
        study. Records of earlier runs of the name that did not finish do
        not stop a new run, and are kept.
    """
    started = session.timestamp(datetime.now(UTC))
    caller = Path(sys._getframe(1).f_code.co_filename)
    script = caller.read_text(encoding="utf-8") if caller.is_file() else None
    return Run(Recorder(session.begin(study, core, name, Path.cwd(), started)), script,
               str(caller) if script is not None else None)
