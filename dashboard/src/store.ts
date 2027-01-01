// One store for what is shared across the page: the study as the server
// described it, which run is shown, which file is open, and file texts
// already fetched. Nothing here is worked out about a run: it is all read.

import { configureStore, createAsyncThunk, createSlice, type PayloadAction } from "@reduxjs/toolkit";
import { useDispatch, useSelector } from "react-redux";
import type { Place, RunGraph, RunOperations, Study } from "./types";

export const loadStudy = createAsyncThunk("page/loadStudy", async (): Promise<Study> => {
  const answer = await fetch("/api/study");
  if (!answer.ok) throw new Error(`the server answered ${answer.status}`);
  return (await answer.json()) as Study;
});

export const loadFile = createAsyncThunk(
  "page/loadFile",
  async ({ run, key }: { run: string; key: string }): Promise<string> => {
    const answer = await fetch(`/api/runs/${encodeURIComponent(run)}/files/${encodeURIComponent(key)}`);
    if (!answer.ok) throw new Error(`the server answered ${answer.status}`);
    return await answer.text();
  },
);

export const loadOperations = createAsyncThunk(
  "page/loadOperations",
  async (run: string): Promise<RunOperations> => {
    const answer = await fetch(`/api/runs/${encodeURIComponent(run)}/operations`);
    if (!answer.ok) throw new Error(`the server answered ${answer.status}`);
    return (await answer.json()) as RunOperations;
  },
);

export const loadGraph = createAsyncThunk("page/loadGraph", async (run: string): Promise<RunGraph> => {
  const answer = await fetch(`/api/runs/${encodeURIComponent(run)}/graph`);
  if (!answer.ok) throw new Error(`the server answered ${answer.status}`);
  return (await answer.json()) as RunGraph;
});

export const textId = (run: string, key: string): string => `${run}/${key}`;

interface PageState {
  study: Study | null;
  problem: string | null;
  run: string | null;
  // A second run to compare the shown one with, or none.
  other: string | null;
  // In a comparison: the step or claim chosen for each run, or none (then the page shows where the runs first differ).
  picked: { first: string | null; second: string | null };
  openFile: string | null;
  // The stretch of the open script to mark and bring into view, when it was opened from a step.
  marked: Place | null;
  texts: Record<string, string>;
  operations: Record<string, RunOperations>;
  // The operation or claim shown in the panel, per run, by its identifier.
  selected: Record<string, string>;
  // Meanings in words (true) or as Lean printed them (false).
  inWords: boolean;
  // The certificate as a readable page (true) or as the file is written (false).
  certificateReadable: boolean;
  // The side panel (runs, study directory, comparison) open (true) or folded away (false).
  sideOpen: boolean;
  // The run's steps and files (false) or its record and core as graphs (true).
  graphShown: boolean;
  graphs: Record<string, RunGraph>;
}

const initialState: PageState = { study: null, problem: null, run: null, other: null, picked: { first: null, second: null }, openFile: null, marked: null, texts: {}, operations: {}, selected: {}, inWords: true, certificateReadable: true, sideOpen: true, graphShown: false, graphs: {} };

const page = createSlice({
  name: "page",
  initialState,
  reducers: {
    runChosen(state, action: PayloadAction<string>) {
      state.run = action.payload;
      if (state.other === action.payload) state.other = null;
      state.picked = { first: null, second: null };
      state.openFile = null;
      state.marked = null;
    },
    fileOpened(state, action: PayloadAction<string>) {
      state.openFile = state.openFile === action.payload ? null : action.payload;
      state.marked = null;
    },
    fileClosed(state) {
      state.openFile = null;
      state.marked = null;
    },
    compared(state, action: PayloadAction<string | null>) {
      state.other = action.payload === state.run ? null : action.payload;
      state.picked = { first: null, second: null };
      state.openFile = null;
      state.marked = null;
    },
    picked(state, action: PayloadAction<{ first?: string | null; second?: string | null }>) {
      state.picked = { ...state.picked, ...action.payload };
      state.openFile = null;
      state.marked = null;
    },
    certificateShownReadable(state, action: PayloadAction<boolean>) {
      state.certificateReadable = action.payload;
    },
    sideShown(state, action: PayloadAction<boolean>) {
      state.sideOpen = action.payload;
    },
    graphChosen(state, action: PayloadAction<boolean>) {
      state.graphShown = action.payload;
    },
    wordsChosen(state, action: PayloadAction<boolean>) {
      state.inWords = action.payload;
    },
    scriptShown(state, action: PayloadAction<Place>) {
      state.openFile = "script";
      state.marked = action.payload;
    },
    selected(state, action: PayloadAction<{ run: string; id: string }>) {
      state.selected[action.payload.run] = action.payload.id;
      state.openFile = null;
      state.marked = null;
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(loadStudy.fulfilled, (state, action) => {
        state.study = action.payload;
        state.operations = {};
        state.graphs = {};
        state.picked = { first: null, second: null };
        state.texts = {};
        state.problem = null;
        const names = action.payload.runs.map((run) => run.name);
        if (state.run === null || !names.includes(state.run)) state.run = names[0] ?? null;
        if (state.other !== null && !names.includes(state.other)) state.other = null;
      })
      .addCase(loadStudy.rejected, (state, action) => {
        state.problem = action.error.message ?? "the study could not be read";
      })
      .addCase(loadOperations.fulfilled, (state, action) => {
        const run = action.meta.arg;
        state.operations[run] = action.payload;
        const ids = [...action.payload.operations.map((o) => o.id), action.payload.claim?.id];
        // The page opens on the claim; with no claim, on the last operation.
        if (!ids.includes(state.selected[run])) {
          const first = action.payload.claim?.id ?? action.payload.operations.at(-1)?.id;
          if (first !== undefined) state.selected[run] = first;
        }
      })
      .addCase(loadGraph.fulfilled, (state, action) => {
        state.graphs[action.meta.arg] = action.payload;
      })
      .addCase(loadFile.fulfilled, (state, action) => {
        state.texts[textId(action.meta.arg.run, action.meta.arg.key)] = action.payload;
      });
  },
});

export const { certificateShownReadable, compared, graphChosen, picked, runChosen, fileOpened, fileClosed, scriptShown, selected, sideShown, wordsChosen } = page.actions;

export const store = configureStore({ reducer: { page: page.reducer } });

export type RootState = ReturnType<typeof store.getState>;
export type AppDispatch = typeof store.dispatch;
export const useAppDispatch = useDispatch.withTypes<AppDispatch>();
export const useAppSelector = useSelector.withTypes<RootState>();
