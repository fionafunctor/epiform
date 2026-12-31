// The panel for the selected operation or claim: three columns.
//   operation: its Python | the meaning before it | the meaning after it
//   claim:     its Python | the derived meaning   | the claimed meaning
// Every formula is shown as Lean printed it into meanings.json.

import { useEffect, useState, type ReactNode } from "react";
import { colourFragment, colourLean } from "./highlight";
import { loadFile, scriptShown, textId, useAppDispatch, useAppSelector, wordsChosen } from "./store";
import { FormulaWords, TypeWords, type Tree } from "./Words";
import type { Check, Claim, Meaning, Operation, Place, RunOperations } from "./types";

function useHtml(make: () => Promise<string> | null, deps: unknown[]): string | null {
  const [html, setHtml] = useState<string | null>(null);
  useEffect(() => {
    let current = true;
    setHtml(null);
    const made = make();
    if (made !== null) void made.then((result) => current && setHtml(result));
    return () => {
      current = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);
  return html;
}

function Lean({ text }: { text: string }) {
  const html = useHtml(() => colourLean(text), [text]);
  return html === null ? (
    <pre className="formula">{text}</pre>
  ) : (
    <div className="formula" dangerouslySetInnerHTML={{ __html: html }} />
  );
}

function Fragment({ script, place, jump }: { script: string; place: Place; jump: boolean }) {
  const dispatch = useAppDispatch();
  const html = useHtml(() => colourFragment(script, place), [script, place]);
  return (
    <div className="fragment">
      <span className="lines">
        {place.line === place.end_line ? `line ${place.line}` : `lines ${place.line} to ${place.end_line}`}
        {jump && (
          <button type="button" className="jump" onClick={() => dispatch(scriptShown(place))}>
            Show in the whole script
          </button>
        )}
      </span>
      {html !== null && <div className="fragment-code" dangerouslySetInnerHTML={{ __html: html }} />}
    </div>
  );
}

// `jump` is off where the whole script cannot be opened beside the fragment (the second run of a comparison).
export function Python({ run, places, described, jump = true }: { run: string; places: Place[]; described: RunOperations; jump?: boolean }) {
  const dispatch = useAppDispatch();
  const script = useAppSelector((state) => state.page.texts[textId(run, "script")]);
  const wanted = places.length > 0;
  useEffect(() => {
    if (wanted && script === undefined) void dispatch(loadFile({ run, key: "script" }));
  }, [dispatch, run, script, wanted]);

  if (!wanted) {
    return (
      <p className="quiet">
        {described.has_positions
          ? "No place in the script was recorded for this step."
          : "This run kept no record of where its steps were written."}
      </p>
    );
  }
  if (script === undefined) return <p className="quiet">Reading the script…</p>;
  return (
    <>
      {places.map((place) => (
        <Fragment key={`${place.line}:${place.column}`} script={script} place={place} jump={jump} />
      ))}
    </>
  );
}

function Checks({ checks }: { checks: Check[] }) {
  if (checks.length === 0) return null;
  return (
    <div className="checks">
      <h4>Checked on the data when this ran</h4>
      <ul>
        {checks.map((check) => (
          <li key={check.check} className={`check-${check.result}`}>
            <span className="check-result">{check.result}</span> {check.check}
            {check.result !== "pass" && <> ({check.count.toLocaleString("en-US")} rows)</>}
          </li>
        ))}
      </ul>
    </div>
  );
}

// A formula in words when words are chosen and Lean gave its structure; else as Lean printed it.
function Formula({ text, tree, role }: { text: string; tree?: Tree | null; role: "type" | "value" | "rows" | "condition" }) {
  const inWords = useAppSelector((state) => state.page.inWords);
  if (!inWords || tree == null) return <Lean text={text} />;
  return role === "type" ? <TypeWords tree={tree} /> : <FormulaWords tree={tree} role={role} />;
}

function MeaningBox({ meaning }: { meaning: Meaning }) {
  const structure = meaning.structure;
  return (
    <dl className="meaning">
      <dt>A row is found by</dt>
      <dd>
        <Formula text={meaning.keys} tree={structure?.keys} role="type" />
      </dd>
      <dt>and holds</dt>
      <dd>
        <Formula text={meaning.values} tree={structure?.values} role="type" />
      </dd>
      <dt>What the value is</dt>
      <dd>
        <Formula text={meaning.meaning} tree={structure?.meaning} role="value" />
      </dd>
      <dt>Which rows exist</dt>
      <dd>
        <Formula text={meaning.rows} tree={structure?.rows} role="rows" />
      </dd>
    </dl>
  );
}

// The switch between words and Lean, with the disclaimer that goes with the words.
export function Switch() {
  const dispatch = useAppDispatch();
  const inWords = useAppSelector((state) => state.page.inWords);
  return (
    <div className="switch">
      <div role="group" aria-label="How meanings are shown">
        <button type="button" aria-pressed={inWords} onClick={() => dispatch(wordsChosen(true))}>
          In words
        </button>
        <button type="button" aria-pressed={!inWords} onClick={() => dispatch(wordsChosen(false))}>
          In Lean
        </button>
      </div>
      {inWords && (
        <span className="disclaimer">
          Plain English translations are for illustrative purposes only. Lean code is the actual source of truth.
        </span>
      )}
    </div>
  );
}

function why(operation: Operation | undefined, described: RunOperations): string {
  if (!described.has_meanings) {
    return "This run has not been verified, so Lean has derived no meanings yet.";
  }
  if (operation?.failed) {
    return `Lean rejected this step (${described.failed_definition}), so its result has no meaning. Open "Lean's output" at the top of the page to read why, in Lean's own words.`;
  }
  if (described.failed_definition !== null) {
    return `Lean stopped at ${described.failed_definition}, before this step, so no meaning was derived here.`;
  }
  return "Lean reported no meaning for this table.";
}

export function Derived({ operation, described }: { operation: Operation | undefined; described: RunOperations }) {
  if (operation?.meaning != null) return <MeaningBox meaning={operation.meaning} />;
  return <p className={operation?.failed ? "quiet failed-text" : "quiet"}>{why(operation, described)}</p>;
}

export function Column({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="column">
      <h3>{title}</h3>
      <div className="column-body">{children}</div>
    </section>
  );
}

// What the script declares the final table to be, as Lean reads the declaration.
export function Claimed({ claim, described }: { claim: Claim; described: RunOperations }) {
  return (
    <>
      {claim.claimed !== null ? (
        <dl className="meaning">
          <dt>
            Declared as <code>{claim.declared.kind}</code>
            {claim.declared.release !== null && <>, release {claim.declared.release}</>}. What the value is
          </dt>
          <dd>
            <Formula text={claim.claimed} tree={claim.structure} role="value" />
          </dd>
        </dl>
      ) : (
        <p className="quiet">
          Declared as <code>{claim.declared.kind}</code>.{" "}
          {described.failed_definition !== null
            ? "The run failed before a meaning was derived for the final claim."
            : "This run has not been verified, so the claim has not been put to Lean yet."}
        </p>
      )}
    </>
  );
}

export function Panel({ run, described }: { run: string; described: RunOperations }) {
  const id = useAppSelector((state) => state.page.selected[run]);
  const makerOf = (table: string | null) => described.operations.find((o) => o.table !== null && o.table === table);
  const claim = described.claim;

  if (claim !== null && claim.id === id) {
    const made = makerOf(claim.table);
    return (
      <>
      <Switch />
      <div className={claim.condition !== null ? "panel with-strip" : "panel"} aria-label="The claim">
        <Column title="The claim, in the script">
          <Python run={run} places={claim.places} described={described} />
        </Column>
        <Column title="What Lean derived for the table">
          <Derived operation={made} described={described} />
        </Column>
        <Column title="What the script claims it is">
          <Claimed claim={claim} described={described} />
        </Column>
        {claim.condition !== null && (
          <section className="strip" aria-label="The condition">
            <h3>Why the verdict is contingent</h3>
            <p>
              Lean proved neither that the claim holds nor that it is false. What it proved is that the table is what
              the script claims exactly at the rows where the condition below holds. Whether it holds depends on the
              data, which Lean never sees, so nothing has checked it.
            </p>
            <Formula text={claim.condition} tree={claim.condition_structure} role="condition" />
          </section>
        )}
      </div>
      </>
    );
  }

  const operation = described.operations.find((candidate) => candidate.id === id);
  if (operation === undefined) return null;
  const inputs = operation.inputs.map(makerOf);
  return (
    <>
    <Switch />
    <div className="panel" aria-label="The selected operation">
      <Column title="In the script">
        <Python run={run} places={operation.places} described={described} />
        <Checks checks={operation.checks} />
      </Column>
      <Column title="Meaning before">
        {inputs.length === 0 ? (
          <p className="quiet">Nothing comes before: this step reads a file.</p>
        ) : (
          inputs.map((input, index) => (
            <div key={operation.inputs[index]} className="input">
              {inputs.length > 1 && <h4>{index === 0 ? "Left table" : "Right table"}</h4>}
              <Derived operation={input} described={described} />
            </div>
          ))
        )}
      </Column>
      <Column title="Meaning after">
        <Derived operation={operation} described={described} />
      </Column>
    </div>
    </>
  );
}
