// View 5 of the dashboard spec: a run's files in the order the stages make
// them, each with who writes it. A box opens the raw file below.

import { fileOpened, useAppDispatch, useAppSelector } from "./store";
import type { Run, StageFile } from "./types";

function Box({ file, run, open }: { file: StageFile; run: Run; open: boolean }) {
  const dispatch = useAppDispatch();
  const isCertificate = file.key === "certificate";
  const classes = ["stage", file.exists ? "present" : "absent", open ? "open" : ""].join(" ");
  return (
    <button
      type="button"
      className={classes}
      disabled={!file.exists}
      aria-pressed={open}
      onClick={() => dispatch(fileOpened(file.key))}
      title={file.exists ? "Show this file" : undefined}
    >
      <span className="stage-title">{file.title}</span>
      <span className="stage-writer">written by {file.written_by}</span>
      {file.exists && file.path !== null ? (
        <span className="stage-path" title={file.path}>
          {file.path.split("/").pop()}
        </span>
      ) : (
        <span className="stage-note">{file.note}</span>
      )}
      {isCertificate && run.verdict !== null && (
        <span className={`verdict verdict-${run.verdict}`}>{run.verdict}</span>
      )}
    </button>
  );
}

export function StageRail({ run }: { run: Run }) {
  const openFile = useAppSelector((state) => state.page.openFile);
  return (
    <ol className="rail" aria-label="The files of this run, in the order they are made">
      {run.files.map((file, index) => (
        <li key={file.key}>
          {index > 0 && <span className="arrow" aria-hidden="true">→</span>}
          <Box file={file} run={run} open={openFile === file.key} />
        </li>
      ))}
    </ol>
  );
}
