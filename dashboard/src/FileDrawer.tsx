// The raw text of the file chosen on the rail, exactly as it is on disk.

import { useEffect, useRef, useState } from "react";
import { Certificate } from "./Certificate";
import { colour } from "./highlight";
import { certificateShownReadable, fileClosed, loadFile, textId, useAppDispatch, useAppSelector } from "./store";
import type { Run } from "./types";

// `beside` is set for the second run of a comparison: its copy of the same file, with the run named.
export function FileDrawer({ run, beside = false, named = false }: { run: Run; beside?: boolean; named?: boolean }) {
  const dispatch = useAppDispatch();
  const key = useAppSelector((state) => state.page.openFile);
  const text = useAppSelector((state) => (key === null ? undefined : state.page.texts[textId(run.name, key)]));
  const marked = useAppSelector((state) => (key === "script" && !beside ? state.page.marked : null));
  const readable = useAppSelector((state) => state.page.certificateReadable) && key === "certificate";
  const described = useAppSelector((state) => state.page.operations[run.name]);
  const comparing = useAppSelector((state) => state.page.other !== null);
  const [html, setHtml] = useState<string | null>(null);
  const shown = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const there = run.files.find((candidate) => candidate.key === key)?.exists ?? false;
    if (key !== null && there && text === undefined) void dispatch(loadFile({ run: run.name, key }));
  }, [dispatch, key, run.name, run.files, text]);

  useEffect(() => {
    let current = true;
    setHtml(null);
    if (key !== null && text !== undefined) {
      void colour(key, text, marked).then((result) => {
        if (current) setHtml(result);
      });
    }
    return () => {
      current = false;
    };
  }, [key, text, marked]);

  // A file opened from a step: bring the marked stretch into view.
  useEffect(() => {
    if (html !== null && marked !== null) {
      shown.current?.querySelector(".called")?.scrollIntoView({ block: "center" });
    }
  }, [html, marked]);

  if (key === null) return null;
  const file = run.files.find((candidate) => candidate.key === key);
  if (file === undefined) return null;
  if (!file.exists) {
    return (
      <section className="drawer" aria-label={`${run.name}: ${file.title}`}>
        <header>
          <div>
            <h2>
              {run.name}: {file.title}
            </h2>
            <p>This run has no such file{file.note !== "" && <>: {file.note}</>}.</p>
          </div>
        </header>
      </section>
    );
  }

  return (
    <section className="drawer" aria-label={named ? `${run.name}: ${file.title}` : file.title}>
      <header>
        <div>
          <h2>
            {named && <>{run.name}: </>}
            {file.title}
          </h2>
          <p>
            <code>{file.path}</code> · written by {file.written_by}
            {file.note !== "" && <> · {file.note}</>}
          </p>
        </div>
        {key === "certificate" && (
          <div className="switch" role="group" aria-label="How the certificate is shown">
            <div role="group">
              <button type="button" aria-pressed={readable} onClick={() => dispatch(certificateShownReadable(true))}>
                Readable
              </button>
              <button type="button" aria-pressed={!readable} onClick={() => dispatch(certificateShownReadable(false))}>
                File as written
              </button>
            </div>
          </div>
        )}
        {!beside && (
          <button type="button" onClick={() => dispatch(fileClosed())}>
            Close
          </button>
        )}
      </header>
      {text === undefined ? (
        <p className="quiet">Reading the file…</p>
      ) : text === "" ? (
        <p className="quiet">
          {key === "lean_output"
            ? "Lean printed nothing. That is the good case: every file it was given compiled, with no errors and no warnings."
            : "The file is empty."}
        </p>
      ) : readable ? (
        <div className="code">
          <Certificate text={text} run={run.name} described={described} steps={!comparing} />
        </div>
      ) : html !== null ? (
        <div className="code" ref={shown} dangerouslySetInnerHTML={{ __html: html }} />
      ) : (
        <pre className="code plain">{text}</pre>
      )}
    </section>
  );
}
