// View 3: two runs side by side. Steps the two runs share are drawn once;
// where they differ the pipeline forks, and each branch ends in its verdict.
//
// What is worked out here exists only for this picture (which steps both
// records hold, and where each run first leaves the other). Nothing a
// pipeline step owns is recomputed: steps are matched by the identifiers in
// the records, and an identifier covers the step and everything before it.

import dagre from "@dagrejs/dagre";
import { Handle, Position, ReactFlow, type Edge, type Node, type NodeProps } from "@xyflow/react";
import "@xyflow/react/style.css";
import { useMemo } from "react";
import { WRITTEN } from "./OperationRow";
import { Claimed, Column, Derived, Python, Switch } from "./Panel";
import { picked, useAppDispatch, useAppSelector } from "./store";
import type { Operation, Run, RunOperations } from "./types";

const WIDTH = 170;
const HEIGHT = 58;

type Side = "both" | "first" | "second";

interface Fork {
  shared: Operation[];
  // For each run, the steps only it has, and those among them where it first leaves the other run.
  own: Record<"first" | "second", Operation[]>;
  parting: Record<"first" | "second", Operation[]>;
}

/** Which steps the two records share, and where each run first leaves the other. */
export function fork(one: RunOperations, two: RunOperations): Fork {
  const inOne = new Set(one.operations.map((operation) => operation.id));
  const inTwo = new Set(two.operations.map((operation) => operation.id));
  const firstSteps = (described: RunOperations, elsewhere: Set<string>) => {
    const own = described.operations.filter((operation) => !elsewhere.has(operation.id));
    const sharedTables = new Set(
      described.operations.filter((operation) => elsewhere.has(operation.id)).map((operation) => operation.table),
    );
    // A run first leaves the other at a step of its own whose inputs all come from shared steps.
    const parting = own.filter((operation) => operation.inputs.every((input) => sharedTables.has(input)));
    return { own, parting };
  };
  const first = firstSteps(one, inTwo);
  const second = firstSteps(two, inOne);
  return {
    shared: one.operations.filter((operation) => inTwo.has(operation.id)),
    own: { first: first.own, second: second.own },
    parting: { first: first.parting, second: second.parting },
  };
}

type CardData = { title: string; note: string; side: Side; kind: "step" | "claim" | "verdict"; parting: boolean; failed: boolean; chosen: boolean };

function Card({ data }: NodeProps<Node<CardData>>) {
  const classes = ["op", `side-${data.side}`, `kind-${data.kind}`];
  if (data.parting) classes.push("parting");
  if (data.failed) classes.push("op-failed");
  if (data.chosen) classes.push("chosen");
  return (
    <div className={classes.join(" ")}>
      <Handle type="target" position={Position.Left} isConnectable={false} />
      {data.kind === "verdict" ? (
        <span className={`verdict verdict-${data.title}`}>{data.title}</span>
      ) : (
        <span className="op-title">{data.title}</span>
      )}
      <span className="op-note">{data.note}</span>
      <Handle type="source" position={Position.Right} isConnectable={false} />
    </div>
  );
}

const nodeTypes = { card: Card };

interface Compared {
  first: Run;
  second: Run;
  one: RunOperations;
  two: RunOperations;
}

export function CompareRow({ first, second, one, two }: Compared) {
  const dispatch = useAppDispatch();
  const chosen = useAppSelector((state) => state.page.picked);
  const { nodes, edges, sides } = useMemo(() => {
    const found = fork(one, two);
    const graph = new dagre.graphlib.Graph();
    graph.setGraph({ rankdir: "LR", nodesep: 12, ranksep: 32, marginx: 4, marginy: 4 });
    graph.setDefaultEdgeLabel(() => ({}));
    const cards = new Map<string, CardData>();
    const edges: Edge[] = [];
    const link = (from: string | undefined, to: string) => {
      if (from === undefined || edges.some((edge) => edge.id === `${from}>${to}`)) return;
      graph.setEdge(from, to);
      edges.push({ id: `${from}>${to}`, source: from, target: to, selectable: false });
    };
    // Which run a box belongs to, for a click: a box both runs share belongs to both.
    const sides = new Map<string, Side>();
    const add = (id: string, data: Omit<CardData, "chosen">) => {
      if (data.kind !== "verdict") sides.set(id, data.side);
      if (cards.has(id)) return;
      const mine = data.side === "both" ? [chosen.first, chosen.second] : [chosen[data.side]];
      cards.set(id, { ...data, chosen: mine.includes(id) });
      graph.setNode(id, { width: WIDTH, height: HEIGHT });
    };
    const sharedIds = new Set(found.shared.map((operation) => operation.id));
    const sameClaim = one.claim !== null && two.claim !== null && one.claim.id === two.claim.id;

    const draw = (side: "first" | "second", run: Run, described: RunOperations) => {
      const maker = new Map<string, string>();
      for (const operation of described.operations) {
        if (operation.table !== null) maker.set(operation.table, operation.id);
        const shared = sharedIds.has(operation.id);
        const parting = found.parting[side].includes(operation);
        add(operation.id, {
          title: WRITTEN[operation.op] ?? operation.op,
          note: operation.failed
            ? "rejected by Lean"
            : shared
              ? "in both runs"
              : parting
                ? `${run.name}: differs from here`
                : run.name,
          side: shared ? "both" : side,
          kind: "step",
          parting,
          failed: operation.failed,
        });
      }
      for (const operation of described.operations) {
        for (const input of operation.inputs) link(maker.get(input), operation.id);
      }
      let last = described.operations.at(-1)?.id;
      const claim = described.claim;
      if (claim !== null) {
        add(claim.id, {
          title: "claim",
          note: sameClaim ? "in both runs" : run.name,
          side: sameClaim ? "both" : side,
          kind: "claim",
          parting: false,
          failed: false,
        });
        if (claim.table !== null) link(maker.get(claim.table), claim.id);
        last = claim.id;
      }
      const verdict = `verdict:${side}`;
      add(verdict, {
        title: run.verdict ?? "not verified",
        note: run.name,
        side,
        kind: "verdict",
        parting: false,
        failed: false,
      });
      link(last, verdict);
    };
    draw("first", first, one);
    draw("second", second, two);
    dagre.layout(graph);

    const nodes: Node<CardData>[] = [...cards].map(([id, data]) => {
      const at = graph.node(id);
      return { id, type: "card", position: { x: at.x - WIDTH / 2, y: at.y - HEIGHT / 2 }, data };
    });
    return { nodes, edges, sides };
  }, [first, second, one, two, chosen]);

  return (
    <div className="operations comparing" aria-label="The two runs' operations">
      <ReactFlow
        key={`${first.name}|${second.name}`}
        nodes={nodes}
        edges={edges}
        nodeTypes={nodeTypes}
        fitView
        fitViewOptions={{ padding: 0.06, maxZoom: 1 }}
        nodesDraggable={false}
        nodesConnectable={false}
        elementsSelectable={false}
        panOnDrag={false}
        zoomOnScroll={false}
        zoomOnPinch={false}
        zoomOnDoubleClick={false}
        preventScrolling={false}
        proOptions={{ hideAttribution: false }}
        onNodeClick={(_, node) => {
          const side = sides.get(node.id);
          if (side === undefined) return;
          // Each run's step is chosen by itself; a step both runs share is chosen for both.
          dispatch(picked(side === "both" ? { first: node.id, second: node.id } : { [side]: node.id }));
        }}
      />
    </div>
  );
}

export function CompareNote({ text }: { text: string }) {
  return <p className="quiet">{text}</p>;
}

function Parting({ side, run, described, steps, jump }: { side: "first" | "second"; run: Run; described: RunOperations; steps: Operation[]; jump: boolean }) {
  return (
    <Column title={`${run.name}: where it differs`}>
      <div className={`side-mark side-${side}`}>
        <span className={`verdict verdict-${run.verdict ?? "none"}`}>{run.verdict ?? "not verified"}</span>
      </div>
      {steps.map((step) => (
        <div key={step.id} className="input">
          <h4>{WRITTEN[step.op] ?? step.op}</h4>
          <Python run={run.name} places={step.places} described={described} jump={jump} />
          <h4 className="after">Meaning after this step</h4>
          <Derived operation={step} described={described} />
        </div>
      ))}
    </Column>
  );
}

// The step or claim chosen for one run: its script lines and its meaning.
function Chosen({ side, run, described, id, jump }: { side: "first" | "second"; run: Run; described: RunOperations; id: string; jump: boolean }) {
  const claim = described.claim !== null && described.claim.id === id ? described.claim : null;
  const step = described.operations.find((operation) => operation.id === id);
  const mark = (
    <div className={`side-mark side-${side}`}>
      <span className={`verdict verdict-${run.verdict ?? "none"}`}>{run.verdict ?? "not verified"}</span>
    </div>
  );
  if (claim !== null) {
    const made = described.operations.find((operation) => operation.table !== null && operation.table === claim.table);
    return (
      <Column title={`${run.name}: the claim`}>
        {mark}
        <Python run={run.name} places={claim.places} described={described} jump={jump} />
        <h4 className="after">What Lean derived for the table</h4>
        <Derived operation={made} described={described} />
        <h4 className="after">What the script claims it is</h4>
        <Claimed claim={claim} described={described} />
      </Column>
    );
  }
  if (step === undefined) return <Column title={run.name}>{mark}</Column>;
  return (
    <Column title={`${run.name}: ${WRITTEN[step.op] ?? step.op}`}>
      {mark}
      <Python run={run.name} places={step.places} described={described} jump={jump} />
      <h4 className="after">Meaning after this step</h4>
      <Derived operation={step} described={described} />
    </Column>
  );
}

export function ComparePanel({ first, second, one, two }: Compared) {
  const dispatch = useAppDispatch();
  const chosen = useAppSelector((state) => state.page.picked);
  const found = useMemo(() => fork(one, two), [one, two]);
  if (found.own.first.length === 0 && found.own.second.length === 0) {
    return <CompareNote text="These two runs recorded the same steps on the same files." />;
  }
  const names = found.shared.map((operation) => WRITTEN[operation.op] ?? operation.op);
  return (
    <>
      <Switch />
      <p className="compare-summary">
        {names.length === 0 ? (
          <>The two runs share no step.</>
        ) : (
          <>
            Both runs share {names.length === 1 ? "one step" : `${names.length} steps`} (
            {names.map((name, index) => (
              <span key={index}>
                {index > 0 && ", "}
                <code>{name}</code>
              </span>
            ))}
            ).
          </>
        )}{" "}
        Every step after the first difference works on a different table, so it is drawn as a different step even where
        the script line is the same. Click a step or a claim in the picture to show it below; each run's is chosen by
        itself, and a step both runs share is chosen for both.
        {(chosen.first !== null || chosen.second !== null) && (
          <button type="button" className="jump" onClick={() => dispatch(picked({ first: null, second: null }))}>
            Show where the runs first differ
          </button>
        )}
      </p>
      <div className="panel two" aria-label="Where the two runs differ">
        {chosen.first === null ? (
          <Parting side="first" run={first} described={one} steps={found.parting.first} jump />
        ) : (
          <Chosen side="first" run={first} described={one} id={chosen.first} jump />
        )}
        {chosen.second === null ? (
          <Parting side="second" run={second} described={two} steps={found.parting.second} jump={false} />
        ) : (
          <Chosen side="second" run={second} described={two} id={chosen.second} jump={false} />
        )}
      </div>
    </>
  );
}
