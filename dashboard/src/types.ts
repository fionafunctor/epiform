// What the server sends. The shapes mirror `epiform.dashboard.study_summary`.

export interface StageFile {
  key: string;
  title: string;
  written_by: string;
  path: string | null;
  exists: boolean;
  note: string;
}

export interface Run {
  name: string;
  verdict: string | null;
  files: StageFile[];
}

export interface Study {
  study_dir: string;
  runs: Run[];
}

// The shapes below mirror `epiform.dashboard.run_operations`.

import type { Tree } from "./Words";

export interface Place {
  line: number;
  column: number;
  end_line: number;
  end_column: number;
}

export interface Meaning {
  definition: string;
  keys: string;
  values: string;
  rows: string;
  meaning: string;
  as_derived: Record<string, string>;
  structure?: Record<string, Tree>;
}

export interface Check {
  check: string;
  property: string;
  result: string;
  count: number;
}

export interface Operation {
  id: string;
  op: string;
  params: unknown;
  table: string | null;
  inputs: string[];
  // For a load: the identifier of the file it read.
  file?: string | null;
  places: Place[];
  checks: Check[];
  // The identifiers of those checks, in the same order, as the certificate names them.
  check_ids?: string[];
  meaning: Meaning | null;
  failed: boolean;
}

export interface Claim {
  id: string;
  table: string | null;
  places: Place[];
  declared: { kind: string | null; release: number | null; roles: Record<string, string> | null };
  claimed: string | null;
  as_written: string | null;
  condition: string | null;
  structure?: Tree | null;
  condition_structure?: Tree | null;
}

export interface RunOperations {
  operations: Operation[];
  claim: Claim | null;
  has_positions: boolean;
  has_meanings: boolean;
  failed_definition: string | null;
}

// One entry of a run record or of a core release, as the server read it.
export interface GraphNode {
  id: string;
  kind: string;
  // A short name for the picture.
  label: string;
  // The entry's statements that do not name another entry: [name, text].
  details: [string, string][];
}

export interface GraphLink {
  source: string;
  target: string;
  label: string;
}

export interface RunGraph {
  run: string;
  record: { nodes: GraphNode[]; links: GraphLink[]; to_core: GraphLink[] };
  core: { release: string; nodes: GraphNode[]; links: GraphLink[] } | null;
  // A record meaning and the core kind whose name it gives: found by name, not written as a link in either file.
  by_name: GraphLink[];
}
