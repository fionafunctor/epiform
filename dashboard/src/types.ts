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
