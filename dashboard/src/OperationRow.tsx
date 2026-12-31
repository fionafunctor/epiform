// The run's operations as a pipeline, left to right, ending in the claim.
// Positions are worked out here (layout is the page's own business); which
// operations exist and how they connect is read from the record.

import dagre from "@dagrejs/dagre";
import { Handle, Position, ReactFlow, type Edge, type Node, type NodeProps } from "@xyflow/react";
import "@xyflow/react/style.css";
import { useMemo } from "react";
import { selected, useAppDispatch, useAppSelector } from "./store";
import type { RunOperations } from "./types";

const WIDTH = 170;
const HEIGHT = 58;

// How each recorded operation is written in a script.
export const WRITTEN: Record<string, string> = {
  load_gtf: "load_gtf",
  load_parquet: "load_parquet",
  join: "join",
  group_by_agg: "group_by · agg",
  with_columns: "with_columns",
};

type CardData = { title: string; note: string; state: "ok" | "failed" | "none" | "claim"; chosen: boolean };

function Card({ data }: NodeProps<Node<CardData>>) {
  return (
    <div className={`op op-${data.state}${data.chosen ? " chosen" : ""}`}>
      <Handle type="target" position={Position.Left} isConnectable={false} />
      <span className="op-title">{data.title}</span>
      <span className="op-note">{data.note}</span>
      <Handle type="source" position={Position.Right} isConnectable={false} />
    </div>
  );
}

const nodeTypes = { card: Card };

export function OperationRow({ run, described }: { run: string; described: RunOperations }) {
  const dispatch = useAppDispatch();
  const chosen = useAppSelector((state) => state.page.selected[run]);

  const { nodes, edges } = useMemo(() => {
    const graph = new dagre.graphlib.Graph();
    graph.setGraph({ rankdir: "LR", nodesep: 14, ranksep: 36, marginx: 4, marginy: 4 });
    graph.setDefaultEdgeLabel(() => ({}));
    const maker = new Map<string, string>();
    for (const operation of described.operations) {
      if (operation.table !== null) maker.set(operation.table, operation.id);
      graph.setNode(operation.id, { width: WIDTH, height: HEIGHT });
    }
    const edges: Edge[] = [];
    const link = (from: string | undefined, to: string) => {
      if (from === undefined) return;
      graph.setEdge(from, to);
      edges.push({ id: `${from}>${to}`, source: from, target: to, selectable: false });
    };
    for (const operation of described.operations) {
      for (const input of operation.inputs) link(maker.get(input), operation.id);
    }
    const claim = described.claim;
    if (claim !== null) {
      graph.setNode(claim.id, { width: WIDTH, height: HEIGHT });
      if (claim.table !== null) link(maker.get(claim.table), claim.id);
    }
    dagre.layout(graph);

    const place = (id: string) => {
      const at = graph.node(id);
      return { x: at.x - WIDTH / 2, y: at.y - HEIGHT / 2 };
    };
    const nodes: Node<CardData>[] = described.operations.map((operation) => ({
      id: operation.id,
      type: "card",
      position: place(operation.id),
      data: {
        title: WRITTEN[operation.op] ?? operation.op,
        note: operation.failed
          ? "rejected by Lean"
          : operation.meaning !== null
            ? operation.meaning.definition
            : described.has_meanings
              ? "no meaning derived"
              : "not verified",
        state: operation.failed ? "failed" : operation.meaning !== null ? "ok" : "none",
        chosen: operation.id === chosen,
      },
    }));
    if (claim !== null) {
      nodes.push({
        id: claim.id,
        type: "card",
        position: place(claim.id),
        data: { title: "claim", note: claim.declared.kind ?? "", state: "claim", chosen: claim.id === chosen },
      });
    }
    return { nodes, edges };
  }, [described, chosen]);

  return (
    <div className="operations" aria-label="Operations">
      <ReactFlow
        nodes={nodes}
        edges={edges}
        nodeTypes={nodeTypes}
        fitView
        fitViewOptions={{ padding: 0.08, maxZoom: 1 }}
        nodesDraggable={false}
        nodesConnectable={false}
        elementsSelectable={false}
        panOnDrag={false}
        zoomOnScroll={false}
        zoomOnPinch={false}
        zoomOnDoubleClick={false}
        preventScrolling={false}
        proOptions={{ hideAttribution: false }}
        onNodeClick={(_, node) => dispatch(selected({ run, id: node.id }))}
      />
    </div>
  );
}
