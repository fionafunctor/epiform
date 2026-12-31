// Syntax colouring for the raw files. Only the three languages the stages
// write are loaded.

import { createHighlighterCore, type HighlighterCore } from "shiki/core";
import { createJavaScriptRegexEngine } from "shiki/engine/javascript";

let highlighter: Promise<HighlighterCore> | null = null;

function ready(): Promise<HighlighterCore> {
  highlighter ??= createHighlighterCore({
    themes: [import("shiki/themes/github-dark-default.mjs")],
    langs: [import("shiki/langs/lean4.mjs"), import("shiki/langs/json.mjs"), import("shiki/langs/python.mjs")],
    engine: createJavaScriptRegexEngine(),
  });
  return highlighter;
}

/** A stretch of a file, counted as in `positions.json`: lines from 1, columns from 0. */
type Stretch = { line: number; column: number; end_line: number; end_column: number };

const LANGUAGE: Record<string, string> = {
  script: "python",
  record: "json",
  generated: "lean4",
  proof: "lean4",
  certificate: "json",
};

/** The file's text as coloured HTML, or null for a file shown as plain text. */
export async function colour(key: string, text: string, marked: Stretch | null = null): Promise<string | null> {
  const lang = LANGUAGE[key];
  if (lang === undefined) return null;
  const lines = text.split("\n");
  const within = (line: number, character: number) => ({
    line: line - 1,
    character: Math.min(character, lines[line - 1]?.length ?? 0),
  });
  const decorations =
    marked !== null && marked.line >= 1 && marked.end_line <= lines.length
      ? [{ start: within(marked.line, marked.column), end: within(marked.end_line, marked.end_column), properties: { class: "called" } }]
      : [];
  return (await ready()).codeToHtml(text, { lang, theme: "github-dark-default", decorations });
}

/** Lines of a Python script as coloured HTML, with one stretch marked. Lines and
 * columns are counted as in `positions.json`: lines from 1, columns from 0. */
export async function colourFragment(
  script: string,
  place: { line: number; column: number; end_line: number; end_column: number },
): Promise<string> {
  const lines = script.split("\n");
  const first = Math.max(1, place.line);
  const last = Math.min(lines.length, place.end_line);
  const shown = lines.slice(first - 1, last).join("\n");
  return (await ready()).codeToHtml(shown, {
    lang: "python",
    theme: "github-dark-default",
    decorations: [
      {
        start: { line: 0, character: Math.min(place.column, lines[first - 1]?.length ?? 0) },
        end: { line: last - first, character: Math.min(place.end_column, lines[last - 1]?.length ?? 0) },
        properties: { class: "called" },
      },
    ],
  });
}

/** A Lean formula as coloured HTML. */
export async function colourLean(text: string): Promise<string> {
  return (await ready()).codeToHtml(text, { lang: "lean4", theme: "github-dark-default" });
}
