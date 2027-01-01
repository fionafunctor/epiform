// The graph page: one run's record and the core release it names, each drawn
// as the entries and links its file holds. Positions, colours and short labels
// exist for the picture alone; every entry and link is as the server read it.

import dagre from "@dagrejs/dagre";
import cytoscape, { type Core, type ElementDefinition } from "cytoscape";
import { useEffect, useMemo, useRef, useState } from "react";
import { loadGraph, useAppDispatch, useAppSelector } from "./store";
import type { GraphLink, GraphNode, RunGraph } from "./types";

const WIDTH = 124;
const HEIGHT = 34;
const RECORD = "box:record";
const CORE = "box:core";

// One colour per kind of entry, in the order the kinds first appear.
const COLOURS = ["#58a6ff", "#3fb950", "#d29922", "#bc8cff", "#f778ba", "#39c5cf", "#ffa657", "#a5d6ff", "#7ee787", "#f85149", "#e3b341", "#d2a8ff", "#56d4dd", "#ff9bce", "#b1ba4b", "#8b949e"];

function colours(kinds: string[]): Record<string, string> {
  return Object.fromEntries(kinds.map((kind, at) => [kind, COLOURS[at % COLOURS.length]]));
}

// Where each node goes: one layered layout per graph. The record's links point from a result back to
// what it came from, so it is laid out bottom to top and the run still reads from the top down.
function place(nodes: GraphNode[], links: GraphLink[], rankdir: "LR" | "BT"): { at: Record<string, { x: number; y: number }>; height: number; width: number } {
  const g = new dagre.graphlib.Graph({ multigraph: true });
  g.setGraph({ rankdir, nodesep: 10, ranksep: rankdir === "BT" ? 26 : 56, marginx: 0, marginy: 0 });
  g.setDefaultEdgeLabel(() => ({}));
  for (const node of nodes) g.setNode(node.id, { width: WIDTH, height: HEIGHT });
  links.forEach((link, at) => g.setEdge(link.source, link.target, {}, String(at)));
  dagre.layout(g);
  const at: Record<string, { x: number; y: number }> = {};
  for (const node of nodes) at[node.id] = { x: g.node(node.id).x, y: g.node(node.id).y };
  return { at, height: g.graph().height ?? 0, width: g.graph().width ?? 0 };
}

function elements(graph: RunGraph, colour: Record<string, string>): ElementDefinition[] {
  const found: ElementDefinition[] = [];
  const record = place(graph.record.nodes, graph.record.links, "BT");
  found.push({ data: { id: RECORD, label: `Run record · ${graph.run}` }, classes: "box", selectable: false });
  for (const node of graph.record.nodes) {
    found.push({ data: { id: node.id, label: node.label, parent: RECORD, colour: colour[node.kind] }, position: record.at[node.id] });
  }
  graph.record.links.forEach((link, at) => found.push({ data: { id: `r${at}`, source: link.source, target: link.target, label: link.label } }));
  if (graph.core !== null) {
    const core = place(graph.core.nodes, graph.core.links, "LR");
    // The two graphs are centred one above the other.
    const shift = (record.width - core.width) / 2;
    found.push({ data: { id: CORE, label: `Core release · ${graph.core.release}` }, classes: "box", selectable: false });
    for (const node of graph.core.nodes) {
      const { x, y } = core.at[node.id];
      found.push({ data: { id: node.id, label: node.label, parent: CORE, colour: colour[node.kind] }, position: { x: x + shift, y: y + record.height + 110 } });
    }
    graph.core.links.forEach((link, at) => found.push({ data: { id: `c${at}`, source: link.source, target: link.target, label: link.label } }));
    graph.record.to_core.forEach((link, at) =>
      found.push({ data: { id: `b${at}`, source: link.source, target: link.target, label: link.label }, classes: "bridge" }),
    );
    graph.by_name.forEach((link, at) =>
      found.push({ data: { id: `n${at}`, source: link.source, target: link.target, label: link.label }, classes: "bridge by-name" }),
    );
  }
  return found;
}

function shade(name: string): string {
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
}

function Legend({ title, nodes, colour }: { title: string; nodes: GraphNode[]; colour: Record<string, string> }) {
  const counts = new Map<string, number>();
  for (const node of nodes) counts.set(node.kind, (counts.get(node.kind) ?? 0) + 1);
  return (
    <div className="legend">
      <h4>{title}</h4>
      <ul>
        {[...counts].map(([kind, count]) => (
          <li key={kind}>
            <span className="dot" style={{ background: colour[kind] }} />
            {kind} <span className="count">{count}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

function Details({ graph, id, choose }: { graph: RunGraph; id: string; choose: (id: string) => void }) {
  const inCore = graph.core?.nodes.find((node) => node.id === id);
  const node = graph.record.nodes.find((candidate) => candidate.id === id) ?? inCore;
  if (node === undefined) return null;
  const all = [...graph.record.nodes, ...(graph.core?.nodes ?? [])];
  const label = (other: string) => all.find((candidate) => candidate.id === other)?.label ?? other;
  const links = [...graph.record.links, ...graph.record.to_core, ...graph.by_name, ...(graph.core?.links ?? [])];
  const out = links.filter((link) => link.source === id);
  const into = links.filter((link) => link.target === id);
  return (
    <div className="entry">
      <p className="entry-kind">
        {node.kind} · {inCore === undefined ? "in the run record" : "in the core release"}
      </p>
      <h3>{node.label}</h3>
      <p className="entry-id">{node.id}</p>
      {node.details.length > 0 && (
        <>
          <h4>What it states</h4>
          <dl>
            {node.details.map(([name, text], at) => (
              <div key={at}>
                <dt>{name}</dt>
                <dd>{text}</dd>
              </div>
            ))}
          </dl>
        </>
      )}
      {out.length > 0 && (
        <>
          <h4>Links from it</h4>
          <ul className="entry-links">
            {out.map((link, at) => (
              <li key={at}>
                {link.label}{" "}
                <button type="button" className="jump" onClick={() => choose(link.target)}>
                  {label(link.target)}
                </button>
              </li>
            ))}
          </ul>
        </>
      )}
      {into.length > 0 && (
        <>
          <h4>Links to it</h4>
          <ul className="entry-links">
            {into.map((link, at) => (
              <li key={at}>
                <button type="button" className="jump" onClick={() => choose(link.source)}>
                  {label(link.source)}
                </button>{" "}
                {link.label}
              </li>
            ))}
          </ul>
        </>
      )}
    </div>
  );
}

export function GraphPage({ run }: { run: string }) {
  const dispatch = useAppDispatch();
  const graph = useAppSelector((state) => state.page.graphs[run]);
  const holder = useRef<HTMLDivElement>(null);
  const drawn = useRef<Core | null>(null);
  const [chosen, setChosen] = useState<string | null>(null);

  useEffect(() => {
    if (graph === undefined) void dispatch(loadGraph(run));
  }, [dispatch, run, graph]);

  const colour = useMemo(() => {
    if (graph === undefined) return {};
    const kinds = [...graph.record.nodes, ...(graph.core?.nodes ?? [])].map((node) => node.kind);
    return colours([...new Set(kinds)]);
  }, [graph]);

  useEffect(() => {
    if (graph === undefined || holder.current === null) return;
    setChosen(null);
    const cy = cytoscape({
      container: holder.current,
      elements: elements(graph, colour),
      layout: { name: "preset", padding: 14 },
      minZoom: 0.2,
      maxZoom: 3,
      style: [
        { selector: "node", style: { shape: "round-rectangle", width: WIDTH, height: HEIGHT, label: "data(label)", "text-valign": "center", "text-halign": "center", "font-size": 13, color: shade("--ink"), "background-color": shade("--paper"), "border-width": 2, "border-color": "data(colour)", "text-wrap": "ellipsis", "text-max-width": `${WIDTH - 12}px` } },
        { selector: "node.box", style: { shape: "round-rectangle", "background-color": shade("--wash"), "background-opacity": 0.6, "border-width": 1, "border-color": shade("--line"), label: "data(label)", "text-valign": "top", "text-halign": "center", "text-margin-y": -6, "text-wrap": "none", "font-size": 20, "font-weight": 600, color: shade("--quiet"), padding: "22px" } },
        { selector: "edge", style: { width: 1.2, "line-color": shade("--line"), "target-arrow-color": shade("--line"), "target-arrow-shape": "triangle", "arrow-scale": 0.8, "curve-style": "bezier", label: "data(label)", "font-size": 9, color: shade("--quiet"), "text-rotation": "autorotate", "text-background-color": shade("--wash"), "text-background-opacity": 0.85, "text-background-padding": "1px" } },
        { selector: "edge.bridge", style: { width: 2, "line-style": "dashed", "line-color": shade("--accent"), "target-arrow-color": shade("--accent"), color: shade("--accent"), "font-size": 12 } },
        { selector: "edge.by-name", style: { "line-style": "dotted", "line-color": shade("--second"), "target-arrow-color": shade("--second"), color: shade("--second") } },
        { selector: "node:selected", style: { "border-width": 4, "background-color": shade("--hover") } },
        { selector: "edge.touching", style: { width: 2.2, "line-color": shade("--ink"), "target-arrow-color": shade("--ink"), color: shade("--ink"), "font-size": 12, "z-index": 9 } },
      ],
    });
    cy.on("select unselect", "node", () => {
      const now = cy.nodes(":selected");
      cy.edges().removeClass("touching");
      now.connectedEdges().addClass("touching");
      setChosen(now.nonempty() ? now.first().id() : null);
    });
    drawn.current = cy;
    return () => {
      drawn.current = null;
      cy.destroy();
    };
  }, [graph, colour]);

  const choose = (id: string) => {
    const cy = drawn.current;
    if (cy === null) return;
    cy.$("node:selected").unselect();
    cy.$id(id).select();
  };

  if (graph === undefined) return <p className="message">Reading the run's record…</p>;
  return (
    <main className="graph-page">
      <div className="graph-holder">
        <div className="graph" ref={holder} aria-label="The run record and the core release as graphs" />
        <button type="button" className="fit" onClick={() => drawn.current?.fit(undefined, 20)}>
          Fit to the window
        </button>
      </div>
      <aside className="graph-side column" aria-label="Kinds of entry and the chosen entry">
        <h3>{chosen === null ? "What is in the two graphs" : "The chosen entry"}</h3>
        <div className="column-body">
          {chosen === null ? (
            <>
              <p className="quiet">
                Each box is one entry, as its file writes it, and each arrow is a statement that names another entry.
                Dashed blue arrows are where this run's record names an entry of the core release by its identifier.
                Dotted amber arrows join a meaning in the record to the core kind whose name it gives: no file writes
                that as a link, so the page finds it by name, as the library does. Click an entry to read what it
                states.
              </p>
              <Legend title={`Run record · ${graph.record.nodes.length} entries`} nodes={graph.record.nodes} colour={colour} />
              {graph.core === null ? (
                <p className="quiet">The record names no core release that this library holds.</p>
              ) : (
                <Legend title={`Core release · ${graph.core.nodes.length} entries`} nodes={graph.core.nodes} colour={colour} />
              )}
            </>
          ) : (
            <>
              <button type="button" className="jump back" onClick={() => drawn.current?.$("node:selected").unselect()}>
                Back to the kinds of entry
              </button>
              <Details graph={graph} id={chosen} choose={choose} />
            </>
          )}
        </div>
      </aside>
    </main>
  );
}
