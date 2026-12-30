// The raw text of the file chosen on the rail, exactly as it is on disk.

import { useEffect, useState } from "react";
import { colour } from "./highlight";
import { fileClosed, loadFile, textId, useAppDispatch, useAppSelector } from "./store";
import type { Run } from "./types";

export function FileDrawer({ run }: { run: Run }) {
  const dispatch = useAppDispatch();
  const key = useAppSelector((state) => state.page.openFile);
  const text = useAppSelector((state) => (key === null ? undefined : state.page.texts[textId(run.name, key)]));
  const [html, setHtml] = useState<string | null>(null);

  useEffect(() => {
    if (key !== null && text === undefined) void dispatch(loadFile({ run: run.name, key }));
  }, [dispatch, key, run.name, text]);

  useEffect(() => {
    let current = true;
    setHtml(null);
    if (key !== null && text !== undefined) {
      void colour(key, text).then((result) => {
        if (current) setHtml(result);
      });
    }
    return () => {
      current = false;
    };
  }, [key, text]);

  if (key === null) return null;
  const file = run.files.find((candidate) => candidate.key === key);
  if (file === undefined) return null;

  return (
    <section className="drawer" aria-label={file.title}>
      <header>
        <div>
          <h2>{file.title}</h2>
          <p>
            <code>{file.path}</code> · written by {file.written_by}
            {file.note !== "" && <> · {file.note}</>}
          </p>
        </div>
        <button type="button" onClick={() => dispatch(fileClosed())}>
          Close
        </button>
      </header>
      {text === undefined ? (
        <p className="quiet">Reading the file…</p>
      ) : text === "" ? (
        <p className="quiet">The file is empty.</p>
      ) : html !== null ? (
        <div className="code" dangerouslySetInnerHTML={{ __html: html }} />
      ) : (
        <pre className="code plain">{text}</pre>
      )}
    </section>
  );
}
