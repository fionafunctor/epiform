import { useEffect } from "react";
import { CompareNote, ComparePanel, CompareRow } from "./Compare";
import { FileDrawer } from "./FileDrawer";
import { OperationRow } from "./OperationRow";
import { Panel } from "./Panel";
import { StageRail } from "./StageRail";
import { compared, loadOperations, loadStudy, runChosen, useAppDispatch, useAppSelector } from "./store";

export function App() {
  const dispatch = useAppDispatch();
  const { study, problem, run: chosen, other, openFile } = useAppSelector((state) => state.page);
  const described = useAppSelector((state) => (chosen === null ? undefined : state.page.operations[chosen]));

  useEffect(() => {
    void dispatch(loadStudy());
  }, [dispatch]);

  const describedOther = useAppSelector((state) => (other === null ? undefined : state.page.operations[other]));

  useEffect(() => {
    if (chosen !== null && study !== null && described === undefined) void dispatch(loadOperations(chosen));
  }, [dispatch, chosen, study, described]);

  useEffect(() => {
    if (other !== null && study !== null && describedOther === undefined) void dispatch(loadOperations(other));
  }, [dispatch, other, study, describedOther]);

  if (problem !== null) {
    return <p className="message">The study could not be read: {problem}.</p>;
  }
  if (study === null) return <p className="message">Reading the study…</p>;

  const run = study.runs.find((candidate) => candidate.name === chosen);
  const otherRun = study.runs.find((candidate) => candidate.name === other);
  return (
    <>
      <header className="top">
        <h1>Epiform</h1>
        <span className="study" title="The study directory being shown">{study.study_dir}</span>
        <button type="button" onClick={() => void dispatch(loadStudy())}>
          Read again
        </button>
      </header>
      {study.runs.length === 0 ? (
        <p className="message">
          This study has no finished run yet. Run a script; it appears here as a folder under <code>runs/</code>.
        </p>
      ) : (
        <>
          <nav className="runs" aria-label="Runs">
            {study.runs.map((candidate) => (
              <button
                key={candidate.name}
                type="button"
                aria-pressed={candidate.name === chosen}
                onClick={() => dispatch(runChosen(candidate.name))}
              >
                {candidate.name}
                <span className={`verdict verdict-${candidate.verdict ?? "none"}`}>
                  {candidate.verdict ?? "not verified"}
                </span>
              </button>
            ))}
            {study.runs.length > 1 && (
              <label className="compare-with">
                Compare with
                <select value={other ?? ""} onChange={(event) => dispatch(compared(event.target.value || null))}>
                  <option value="">no other run</option>
                  {study.runs
                    .filter((candidate) => candidate.name !== chosen)
                    .map((candidate) => (
                      <option key={candidate.name} value={candidate.name}>
                        {candidate.name}
                      </option>
                    ))}
                </select>
              </label>
            )}
          </nav>
          {run !== undefined && (
            <main>
              <StageRail run={run} />
              {described === undefined ? null : otherRun === undefined || describedOther === undefined ? (
                <OperationRow run={run.name} described={described} />
              ) : (
                <CompareRow first={run} second={otherRun} one={described} two={describedOther} />
              )}
              {openFile !== null ? (
                otherRun === undefined ? (
                  <FileDrawer run={run} />
                ) : (
                  <div className="drawers" aria-label="The same file in the two runs">
                    <FileDrawer run={run} named />
                    <FileDrawer run={otherRun} named beside />
                  </div>
                )
              ) : described === undefined ? null : otherRun === undefined ? (
                <Panel run={run.name} described={described} />
              ) : describedOther === undefined ? (
                <CompareNote text="Reading the other run…" />
              ) : (
                <ComparePanel first={run} second={otherRun} one={described} two={describedOther} />
              )}
            </main>
          )}
        </>
      )}
    </>
  );
}
