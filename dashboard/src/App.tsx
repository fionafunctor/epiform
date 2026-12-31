import { useEffect } from "react";
import { FileDrawer } from "./FileDrawer";
import { OperationRow } from "./OperationRow";
import { Panel } from "./Panel";
import { StageRail } from "./StageRail";
import { loadOperations, loadStudy, runChosen, useAppDispatch, useAppSelector } from "./store";

export function App() {
  const dispatch = useAppDispatch();
  const { study, problem, run: chosen, openFile } = useAppSelector((state) => state.page);
  const described = useAppSelector((state) => (chosen === null ? undefined : state.page.operations[chosen]));

  useEffect(() => {
    void dispatch(loadStudy());
  }, [dispatch]);

  useEffect(() => {
    if (chosen !== null && study !== null && described === undefined) void dispatch(loadOperations(chosen));
  }, [dispatch, chosen, study, described]);

  if (problem !== null) {
    return <p className="message">The study could not be read: {problem}.</p>;
  }
  if (study === null) return <p className="message">Reading the study…</p>;

  const run = study.runs.find((candidate) => candidate.name === chosen);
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
          </nav>
          {run !== undefined && (
            <main>
              <StageRail run={run} />
              {described !== undefined && <OperationRow run={run.name} described={described} />}
              {openFile !== null ? (
                <FileDrawer run={run} />
              ) : (
                described !== undefined && <Panel run={run.name} described={described} />
              )}
            </main>
          )}
        </>
      )}
    </>
  );
}
