// Syntax colouring for the raw files. Only the three languages the stages
// write are loaded.

import { createHighlighterCore, type HighlighterCore } from "shiki/core";
import { createJavaScriptRegexEngine } from "shiki/engine/javascript";

let highlighter: Promise<HighlighterCore> | null = null;

function ready(): Promise<HighlighterCore> {
  highlighter ??= createHighlighterCore({
    themes: [import("shiki/themes/github-light.mjs")],
    langs: [import("shiki/langs/lean4.mjs"), import("shiki/langs/json.mjs"), import("shiki/langs/python.mjs")],
    engine: createJavaScriptRegexEngine(),
  });
  return highlighter;
}

const LANGUAGE: Record<string, string> = {
  script: "python",
  record: "json",
  generated: "lean4",
  proof: "lean4",
  certificate: "json",
};

/** The file's text as coloured HTML, or null for a file shown as plain text. */
export async function colour(key: string, text: string): Promise<string | null> {
  const lang = LANGUAGE[key];
  if (lang === undefined) return null;
  return (await ready()).codeToHtml(text, { lang, theme: "github-light" });
}
