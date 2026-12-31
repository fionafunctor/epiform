// View 2: the certificate as a page a person can read, in the order the
// console report prints it. Every fact is shown under the heading the
// certificate itself files it under (proved by Lean, checked on the data at
// run time, assumed), and each line opens to show where it comes from.
//
// Nothing is worked out here about the run: every word of a fact is the
// certificate's. The page only looks up which step or file an identifier
// in the certificate names.

import type { ReactNode } from "react";
import { WRITTEN } from "./OperationRow";
import { fileOpened, selected, useAppDispatch } from "./store";
import type { RunOperations } from "./types";

interface Origin {
  name: string;
  kind: string;
  module: string | null;
  from: string;
}

interface Proof {
  goal?: string;
  proof?: string;
  statement?: string;
  condition?: { lean: string };
  meaning_theorems?: string[];
  known_wrong_theorems?: string[];
  axioms?: string[];
  origins?: Origin[];
  generated_file_sha256?: string;
  proof_file_sha256?: string | null;
}

interface CheckLine {
  check: string;
  property: string;
  statement: string;
  result: string;
  count: number;
  used_in_proof?: boolean;
  licenses?: string;
}

interface Assumed {
  kind: string;
  source: string;
  statement: string;
  file?: string;
  identification_tier?: string;
  lean?: string;
}

interface Side {
  column: string;
  release: number;
  lean_type: string;
}

interface Output {
  table: string;
  claim: string;
  verdict: string;
  meaning: { kind: string; release: number | null; roles: Record<string, string> };
  proved: Proof[];
  checked_at_run_time: CheckLine[];
  assumed: Assumed[];
  rows_covered?: { of: string; lean: string };
  characterization?: Proof;
  failure?: {
    stage: string;
    reason?: string;
    lean_output?: string;
    at_table?: string;
    at_definition?: string;
    left?: Side;
    right?: Side;
    generated_file_sha256?: string;
  };
}

interface CertificateFile {
  certificate_version: string;
  run: string;
  study: string;
  core: string;
  outputs: Output[];
}

// Which body of files a name is declared in, as the certificate's `from` says.
const FROM: Record<string, string> = {
  "proof-file": "the proof file",
  "generated-file": "the generated Lean file",
  "epiform-library": "Epiform's Lean library",
  mathlib: "Mathlib",
  lean: "Lean's own library",
  other: "elsewhere",
};

// A line of the certificate; opening it shows where the line comes from.
function Line({ head, children }: { head: ReactNode; children: ReactNode }) {
  return (
    <details className="cert-line">
      <summary>{head}</summary>
      <div className="cert-where">{children}</div>
    </details>
  );
}

function Fact({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="cert-fact">
      <span className="cert-label">{label}</span>
      <span>{children}</span>
    </div>
  );
}

interface Shown {
  run: string;
  described: RunOperations | undefined;
  // Off where a step cannot be shown from here (in a comparison of two runs).
  steps: boolean;
}

function StepButton({ id, shown, children }: { id: string | undefined; shown: Shown; children: ReactNode }) {
  const dispatch = useAppDispatch();
  if (id === undefined || !shown.steps) return null;
  return (
    <button type="button" className="jump" onClick={() => dispatch(selected({ run: shown.run, id }))}>
      {children}
    </button>
  );
}

function FileButton({ file, children }: { file: string; children: ReactNode }) {
  const dispatch = useAppDispatch();
  return (
    <button type="button" className="jump" onClick={() => dispatch(fileOpened(file))}>
      {children}
    </button>
  );
}

function Name({ name, origins }: { name: string; origins: Origin[] | undefined }) {
  const origin = origins?.find((candidate) => candidate.name === name);
  const head = (
    <>
      <code>{name}</code>
      {origin !== undefined && <span className={`origin origin-${origin.from}`}>{FROM[origin.from] ?? origin.from}</span>}
    </>
  );
  if (origin === undefined) {
    return <Line head={head}>This certificate does not say where the name is declared.</Line>;
  }
  return (
    <Line head={head}>
      <Fact label="what it is">{origin.kind}</Fact>
      <Fact label="declared in">{FROM[origin.from] ?? origin.from}</Fact>
      <Fact label="Lean module">{origin.module === null ? "not reported" : <code>{origin.module}</code>}</Fact>
      {origin.from === "proof-file" && <FileButton file="proof">Open the proof file</FileButton>}
      {origin.from === "generated-file" && <FileButton file="generated">Open the generated Lean file</FileButton>}
    </Line>
  );
}

function Names({ label, names, origins }: { label: string; names: string[] | undefined; origins: Origin[] | undefined }) {
  if (names === undefined) return null;
  return (
    <div className="cert-group">
      <h4>{label}</h4>
      {names.length === 0 ? <p className="quiet">none</p> : names.map((name) => <Name key={name} name={name} origins={origins} />)}
    </div>
  );
}

function ProofEntry({ entry }: { entry: Proof }) {
  return (
    <>
      {entry.statement !== undefined && <p className="cert-statement">{entry.statement}</p>}
      {entry.condition !== undefined && (
        <div className="cert-group">
          <h4>Condition, as Lean prints it</h4>
          <pre className="formula">{entry.condition.lean}</pre>
        </div>
      )}
      <Names label="Goal" names={entry.goal === undefined ? undefined : [entry.goal]} origins={entry.origins} />
      <Names label="Proof" names={entry.proof === undefined ? undefined : [entry.proof]} origins={entry.origins} />
      <Names label="Meaning theorems the proof uses" names={entry.meaning_theorems} origins={entry.origins} />
      <Names label="Known-wrong theorems the proof uses" names={entry.known_wrong_theorems} origins={entry.origins} />
      <Names label="Axioms the proof depends on" names={entry.axioms} origins={entry.origins} />
      <div className="cert-group">
        <h4>The files Lean checked</h4>
        <Line head={<>Generated Lean file and proof file, by checksum</>}>
          <Fact label="generated file, SHA-256">
            <code>{entry.generated_file_sha256}</code>
          </Fact>
          <Fact label="proof file, SHA-256">
            {entry.proof_file_sha256 == null ? "no proof file" : <code>{entry.proof_file_sha256}</code>}
          </Fact>
          <FileButton file="generated">Open the generated Lean file</FileButton>
          {entry.proof_file_sha256 != null && <FileButton file="proof">Open the proof file</FileButton>}
        </Line>
      </div>
    </>
  );
}

function CheckRow({ check, shown }: { check: CheckLine; shown: Shown }) {
  const step = shown.described?.operations.find((operation) =>
    (operation.check_ids ?? []).includes(check.check),
  );
  const note =
    check.licenses !== undefined
      ? `licenses ${check.licenses}`
      : check.used_in_proof === undefined
        ? null
        : check.used_in_proof
          ? "used in the proof"
          : "not used in the proof";
  return (
    <Line
      head={
        <>
          <span className={`cert-result cert-${check.result}`}>{check.result}</span>
          <span className="cert-property">{check.property}</span>
          <span>{check.statement}</span>
          {note !== null && <span className="cert-note">{note}</span>}
        </>
      }
    >
      <Fact label="checked by">
        {step === undefined ? "a step this page could not find in the run record" : <>the <code>{WRITTEN[step.op] ?? step.op}</code> step, when it ran</>}
      </Fact>
      <Fact label="rows that failed">{check.count.toLocaleString("en-US")}</Fact>
      <Fact label="check">
        <code>{check.check}</code>
      </Fact>
      <StepButton id={step?.id} shown={shown}>
        Show this step
      </StepButton>
    </Line>
  );
}

function AssumedRow({ entry, shown }: { entry: Assumed; shown: Shown }) {
  const step = entry.file === undefined ? undefined : shown.described?.operations.find((operation) => operation.file === entry.file);
  return (
    <Line
      head={
        <>
          <span className="cert-source">{entry.source}</span>
          <span>{entry.statement}</span>
          {entry.lean !== undefined && <code className="cert-note">{entry.lean}</code>}
        </>
      }
    >
      <Fact label="kind of assumption">{entry.kind}</Fact>
      <Fact label="stated by">{entry.source}</Fact>
      {entry.lean !== undefined && (
        <Fact label="in the generated Lean file as">
          <code>{entry.lean}</code>
        </Fact>
      )}
      {entry.file !== undefined && (
        <Fact label="file">
          <code>{entry.file}</code>
        </Fact>
      )}
      {entry.identification_tier !== undefined && <Fact label="file recognised by">{entry.identification_tier}</Fact>}
      {step !== undefined && (
        <Fact label="read by">
          the <code>{WRITTEN[step.op] ?? step.op}</code> step
        </Fact>
      )}
      <StepButton id={step?.id} shown={shown}>
        Show the step that reads this file
      </StepButton>
      {entry.lean !== undefined && <FileButton file="generated">Open the generated Lean file</FileButton>}
    </Line>
  );
}

function Section({ title, kind, children }: { title: string; kind: string; children: ReactNode }) {
  return (
    <section className={`cert-section cert-${kind}`}>
      <h3>{title}</h3>
      {children}
    </section>
  );
}

function OutputView({ output, shown }: { output: Output; shown: Shown }) {
  const proofs = [...output.proved, ...(output.characterization === undefined ? [] : [output.characterization])];
  const failure = output.failure;
  const failedStep = failure?.at_table === undefined ? undefined : shown.described?.operations.find((o) => o.table === failure.at_table);
  return (
    <>
      <Section title="Claim" kind="claim">
        <Line
          head={
            <>
              <span className={`verdict verdict-${output.verdict}`}>{output.verdict}</span>
              <span>
                Declared as <code>{output.meaning.kind}</code>
                {output.meaning.release !== null && <>, release {output.meaning.release}</>}
              </span>
            </>
          }
        >
          <Fact label="column roles">
            {Object.entries(output.meaning.roles).map(([role, column], index) => (
              <span key={role}>
                {index > 0 && ", "}
                {role}: <code>{column}</code>
              </span>
            ))}
          </Fact>
          <Fact label="claim">
            <code>{output.claim}</code>
          </Fact>
          <Fact label="table">
            <code>{output.table}</code>
          </Fact>
          <StepButton id={output.claim} shown={shown}>
            Show the claim in the script
          </StepButton>
        </Line>
      </Section>

      {failure !== undefined && (
        <Section title="Failure" kind="failure">
          <Line
            head={
              <>
                <span className="cert-result cert-fail">{failure.stage}</span>
                {failure.reason !== undefined && <span>{failure.reason}</span>}
                {failure.at_definition !== undefined && <code className="cert-note">{failure.at_definition}</code>}
              </>
            }
          >
            {failure.left !== undefined && (
              <Fact label="left of the join">
                column <code>{failure.left.column}</code>, release {failure.left.release}, <code>{failure.left.lean_type}</code>
              </Fact>
            )}
            {failure.right !== undefined && (
              <Fact label="right of the join">
                column <code>{failure.right.column}</code>, release {failure.right.release}, <code>{failure.right.lean_type}</code>
              </Fact>
            )}
            {failure.generated_file_sha256 !== undefined && (
              <Fact label="generated file, SHA-256">
                <code>{failure.generated_file_sha256}</code>
              </Fact>
            )}
            <StepButton id={failedStep?.id} shown={shown}>
              Show this step
            </StepButton>
            <FileButton file="lean_output">Open Lean's output</FileButton>
          </Line>
        </Section>
      )}

      <Section title="Proved by Lean" kind="proved">
        {proofs.length === 0 ? (
          <p className="quiet">Nothing: the certificate lists no proof.</p>
        ) : (
          proofs.map((entry, index) => <ProofEntry key={index} entry={entry} />)
        )}
        {output.rows_covered !== undefined && (
          <div className="cert-group">
            <h4>Rows the output covers</h4>
            <Line head={<code>{output.rows_covered.of}</code>}>
              <Fact label="as Lean prints it">
                <pre className="formula">{output.rows_covered.lean}</pre>
              </Fact>
              <FileButton file="generated">Open the generated Lean file</FileButton>
            </Line>
          </div>
        )}
      </Section>

      <Section title="Checked on the data at run time" kind="checked">
        {output.checked_at_run_time.length === 0 ? (
          <p className="quiet">Nothing.</p>
        ) : (
          output.checked_at_run_time.map((check) => <CheckRow key={check.check} check={check} shown={shown} />)
        )}
      </Section>

      <Section title="Assumed" kind="assumed">
        {output.assumed.length === 0 ? (
          <p className="quiet">Nothing.</p>
        ) : (
          output.assumed.map((entry, index) => <AssumedRow key={index} entry={entry} shown={shown} />)
        )}
      </Section>
    </>
  );
}

export function Certificate({ text, run, described, steps }: { text: string } & Shown) {
  let certificate: CertificateFile;
  try {
    certificate = JSON.parse(text) as CertificateFile;
  } catch {
    return <p className="quiet">The certificate file could not be read as JSON. Switch to the file as written to see it.</p>;
  }
  if (!Array.isArray(certificate.outputs)) {
    return <p className="quiet">The certificate has no outputs. Switch to the file as written to see it.</p>;
  }
  return (
    <div className="cert">
      <p className="cert-top">
        Run <code>{certificate.run}</code> · study <code>{certificate.study}</code> · core <code>{certificate.core}</code> ·
        Click a line to see where it comes from.
      </p>
      {certificate.outputs.map((output) => (
        <OutputView key={output.claim} output={output} shown={{ run, described, steps }} />
      ))}
    </div>
  );
}
