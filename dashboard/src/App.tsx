import { useEffect } from "react";
import { CompareNote, ComparePanel, CompareRow } from "./Compare";
import { FileDrawer } from "./FileDrawer";
import { GraphPage } from "./Graph";
import { OperationRow } from "./OperationRow";
import { Panel } from "./Panel";
import { StageRail } from "./StageRail";
import { compared, graphChosen, loadOperations, loadStudy, runChosen, sideShown, useAppDispatch, useAppSelector } from "./store";

export function App() {
  const dispatch = useAppDispatch();
  const { study, problem, run: chosen, other, openFile, sideOpen, graphShown } = useAppSelector((state) => state.page);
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
      <aside className={sideOpen ? "side" : "side folded"} aria-label="Study and runs">
        <div className="side-head">
          {sideOpen && <h1>Epiform</h1>}
          <button
            type="button"
            className="fold"
            aria-expanded={sideOpen}
            title={sideOpen ? "Fold the side panel away" : "Open the side panel"}
            onClick={() => dispatch(sideShown(!sideOpen))}
          >
            {sideOpen ? "«" : "»"}
          </button>
        </div>
        {sideOpen && (
          <>
            <section>
              <h2>Study directory</h2>
              <p className="study">{study.study_dir}</p>
              <button type="button" onClick={() => void dispatch(loadStudy())}>
                Read again
              </button>
            </section>
            <section>
              <h2>Runs</h2>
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
            </section>
            <section>
              <h2>Show</h2>
              <nav className="runs views" aria-label="What the page shows">
                <button type="button" aria-pressed={!graphShown} onClick={() => dispatch(graphChosen(false))}>
                  Steps and files
                </button>
                <button type="button" aria-pressed={graphShown} onClick={() => dispatch(graphChosen(true))}>
                  Record and core graphs
                </button>
              </nav>
            </section>
            {study.runs.length > 1 && !graphShown && (
              <section>
                <h2>Compare with</h2>
                <select
                  aria-label="Compare with"
                  className="compare-with"
                  value={other ?? ""}
                  onChange={(event) => dispatch(compared(event.target.value || null))}
                >
                  <option value="">no other run</option>
                  {study.runs
                    .filter((candidate) => candidate.name !== chosen)
                    .map((candidate) => (
                      <option key={candidate.name} value={candidate.name}>
                        {candidate.name}
                      </option>
                    ))}
                </select>
              </section>
            )}
          </>
        )}
      </aside>
      <div className="page">
        {/* With the panel folded away, the page still says which run it shows. */}
        {!sideOpen && run !== undefined && (
          <p className="shown-run">
            <strong>{run.name}</strong>
            <span className={`verdict verdict-${run.verdict ?? "none"}`}>{run.verdict ?? "not verified"}</span>
            {graphShown && <span>record and core graphs</span>}
            {!graphShown && otherRun !== undefined && (
              <>
                <span>compared with</span>
                <strong>{otherRun.name}</strong>
                <span className={`verdict verdict-${otherRun.verdict ?? "none"}`}>
                  {otherRun.verdict ?? "not verified"}
                </span>
              </>
            )}
          </p>
        )}
        {study.runs.length === 0 ? (
          <p className="message">
            This study has no finished run yet. Run a script; it appears here as a folder under <code>runs/</code>.
          </p>
        ) : (
          <>
          {run !== undefined && graphShown && <GraphPage run={run.name} />}
          {run !== undefined && !graphShown && (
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
      </div>
    </>
  );
}
