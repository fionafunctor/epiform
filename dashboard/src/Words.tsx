// A formula in words. The only English that describes the science comes from
// the phrases written beside Lean definitions (`@[words ...]`); everything
// else here is a fixed drawing rule for one shape of formula (a sum, a count,
// a division, ...). A shape with no rule is shown as Lean printed it, so the
// page never says more than the formula does.

import type { ReactNode } from "react";

export interface Tree {
  kind: string;
  lean: string;
  [field: string]: unknown;
}

// What a bound variable stands for: one thing with a letter, or a pair of such.
type Shape = { letter: string; noun: string } | { left: Shape; right: Shape };
type Names = { shapes: Record<string, Shape>; used: Set<string> };

const child = (tree: Tree, field: string): Tree => tree[field] as Tree;
const isPair = (shape: Shape): shape is { left: Shape; right: Shape } => "left" in shape;

function fill(phrase: string, values: Record<string, ReactNode>): ReactNode[] {
  return phrase.split(/(\{[^}]*\})/).map((piece, index) => {
    if (!piece.startsWith("{")) return piece;
    const slot = piece.slice(1, -1);
    return (
      <span key={index} className="slot">
        {values[slot] ?? <i>{slot}</i>}
      </span>
    );
  });
}

// The argument pattern of a phrase: "_ r t" or "_ map (s, g)".
function pattern(slots: string): (string | [string, string])[] {
  return [...slots.matchAll(/\(\s*(\w+)\s*,\s*(\w+)\s*\)|(\S+)/g)].map((found) =>
    found[3] !== undefined ? found[3] : [found[1], found[2]],
  );
}

// The noun a type is read as: its phrase, or for a bare type variable its own name.
function typeNoun(type: Tree, names: Names): ReactNode {
  if (type.kind === "named") return named(type, names);
  if (type.kind === "var") return String(type.name).toLowerCase();
  return <code>{type.lean}</code>;
}

function shortNoun(type: Tree): string {
  if (type.kind === "named") return String(type.phrase).split(" ")[0];
  if (type.kind === "var") return String(type.name).toLowerCase();
  return "value";
}

function letterFor(noun: string, used: Set<string>): string {
  let letter = noun[0] ?? "x";
  while (used.has(letter)) letter += "′";
  used.add(letter);
  return letter;
}

function shapeOf(type: Tree, used: Set<string>): Shape {
  if (type.kind === "pair_type") {
    const left = shapeOf(child(type, "left"), used);
    return { left, right: shapeOf(child(type, "right"), used) };
  }
  const noun = shortNoun(type);
  return { letter: letterFor(noun, used), noun };
}

function bind(tree: Tree, names: Names): { names: Names; shape: Shape } {
  const used = new Set(names.used);
  const shape = shapeOf(child(tree, "type"), used);
  // Keyed by the binder's identity, not its name: Lean lets two binders share a name.
  return { names: { shapes: { ...names.shapes, [String(tree.id)]: shape }, used }, shape };
}

// A variable or a part of one, as the thing it was bound to; null for anything else.
function resolve(tree: Tree, names: Names): Shape | null {
  if (tree.kind === "var") return names.shapes[String(tree.id)] ?? null;
  if (tree.kind === "part") {
    const whole = resolve(child(tree, "of"), names);
    if (whole === null || !isPair(whole)) return null;
    return tree.index === 1 ? whole.left : whole.right;
  }
  return null;
}

function shown(shape: Shape): ReactNode {
  if (!isPair(shape)) return <i>{shape.letter}</i>;
  return (
    <>
      ({shown(shape.left)}, {shown(shape.right)})
    </>
  );
}

function introduced(shape: Shape): ReactNode {
  if (!isPair(shape)) {
    return (
      <>
        {shape.noun} <i>{shape.letter}</i>
      </>
    );
  }
  return (
    <>
      {introduced(shape.left)} and {introduced(shape.right)}
    </>
  );
}

// The two halves of something that is a pair, when they can be told apart.
function halves(tree: Tree, names: Names): [ReactNode, ReactNode] | null {
  if (tree.kind === "pair") return [draw(child(tree, "left"), names), draw(child(tree, "right"), names)];
  const shape = resolve(tree, names);
  if (shape !== null && isPair(shape)) return [shown(shape.left), shown(shape.right)];
  return null;
}

function named(tree: Tree, names: Names): ReactNode {
  const args = tree.args as Tree[];
  const values: Record<string, ReactNode> = {};
  pattern(String(tree.slots)).forEach((entry, index) => {
    const arg = args[index];
    if (arg === undefined || entry === "_") return;
    if (typeof entry === "string") {
      values[entry] = draw(arg, names);
      return;
    }
    const both = halves(arg, names);
    if (both !== null) [values[entry[0]], values[entry[1]]] = both;
  });
  return (
    <span className="named" title={tree.lean}>
      {fill(String(tree.phrase), values)}
    </span>
  );
}

const between = (tree: Tree, names: Names, sign: string): ReactNode => (
  <>
    {draw(child(tree, "left"), names)} {sign} {draw(child(tree, "right"), names)}
  </>
);

/** One formula, drawn. */
export function draw(tree: Tree, names: Names): ReactNode {
  switch (tree.kind) {
    case "named":
      return named(tree, names);
    case "number":
      return String(tree.value);
    case "same_number": // a number carried into another number type: the same number
      return draw(child(tree, "of"), names);
    case "var":
    case "part": {
      const shape = resolve(tree, names);
      return shape !== null ? shown(shape) : <code>{tree.lean}</code>;
    }
    case "pair":
      return (
        <>
          ({draw(child(tree, "left"), names)}, {draw(child(tree, "right"), names)})
        </>
      );
    case "add":
      return between(tree, names, "+");
    case "not_equal":
      return between(tree, names, "≠");
    case "at_most":
      return between(tree, names, "≤");
    case "or":
    case "and": {
      // "a and b or c" can be read two ways: bracket a half that mixes the two words.
      const half = (side: Tree) =>
        (side.kind === "or" || side.kind === "and") && side.kind !== tree.kind ? (
          <>({draw(side, names)})</>
        ) : (
          draw(side, names)
        );
      return (
        <>
          {half(child(tree, "left"))} {tree.kind} {half(child(tree, "right"))}
        </>
      );
    }
    case "equal": {
      // Two pairs are equal exactly when their halves are: say it half by half.
      const left = halves(child(tree, "left"), names);
      const right = halves(child(tree, "right"), names);
      if (left !== null && right !== null) {
        return (
          <>
            {left[0]} = {right[0]} and {left[1]} = {right[1]}
          </>
        );
      }
      return between(tree, names, "=");
    }
    case "divide":
      return (
        <span className="fraction">
          <span className="over">{draw(child(tree, "left"), names)}</span>
          <span className="under">{draw(child(tree, "right"), names)}</span>
        </span>
      );
    case "log":
      return <>log({draw(child(tree, "of"), names)})</>;
    case "true":
      return "always";
    case "sum": {
      const inner = bind(tree, names);
      const where = tree.where as Tree | null;
      return (
        <span className="sum">
          <span className="sigma">
            <span className="sign">Σ</span>
            <span className="range">
              over every {introduced(inner.shape)}
              {where !== null && <> with {draw(where, inner.names)}</>}
            </span>
          </span>
          <span className="summand">{draw(child(tree, "of"), inner.names)}</span>
        </span>
      );
    }
    case "count": {
      const inner = bind(tree, names);
      return (
        <span className="count">
          (the number of choices of {introduced(inner.shape)} with {draw(child(tree, "where"), inner.names)})
        </span>
      );
    }
    case "exists": {
      const inner = bind(tree, names);
      return (
        <>
          there is a {introduced(inner.shape)} with {draw(child(tree, "where"), inner.names)}
        </>
      );
    }
    case "fun": {
      const inner = bind(tree, names);
      return (
        <>
          for {introduced(inner.shape)}: {draw(child(tree, "body"), inner.names)}
        </>
      );
    }
    default:
      return <code>{tree.lean}</code>;
  }
}

const nothing: Names = { shapes: {}, used: new Set() };

/** A type, as the things a row is found by or holds. */
export function TypeWords({ tree }: { tree: Tree }) {
  const parts = (type: Tree): ReactNode =>
    type.kind === "pair_type" ? (
      <>
        {parts(child(type, "left"))} and {parts(child(type, "right"))}
      </>
    ) : (
      typeNoun(type, nothing)
    );
  return <span className="words">{parts(tree)}</span>;
}

/** What a value is, which rows exist, or a condition: a formula of the row's key. */
export function FormulaWords({ tree, role }: { tree: Tree; role: "value" | "rows" | "condition" }) {
  if (tree.kind !== "fun") return <span className="words">{draw(tree, nothing)}</span>;
  const inner = bind(tree, nothing);
  const body = child(tree, "body");
  const row = introduced(inner.shape);
  if (role === "rows") {
    return (
      <span className="words">
        {body.kind === "true" ? (
          <>every {row}</>
        ) : (
          <>
            each {row} for which {draw(body, inner.names)}
          </>
        )}
      </span>
    );
  }
  return (
    <span className="words">
      <span className="for">
        {role === "value" ? "for" : "at the row of"} {row}:
      </span>
      <span className="body">{draw(body, inner.names)}</span>
    </span>
  );
}
