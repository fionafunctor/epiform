// One store for what is shared across the page: the study as the server
// described it, which run is shown, which file is open, and file texts
// already fetched. Nothing here is worked out about a run: it is all read.

import { configureStore, createAsyncThunk, createSlice, type PayloadAction } from "@reduxjs/toolkit";
import { useDispatch, useSelector } from "react-redux";
import type { Study } from "./types";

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

export const textId = (run: string, key: string): string => `${run}/${key}`;

interface PageState {
  study: Study | null;
  problem: string | null;
  run: string | null;
  openFile: string | null;
  texts: Record<string, string>;
}

const initialState: PageState = { study: null, problem: null, run: null, openFile: null, texts: {} };

const page = createSlice({
  name: "page",
  initialState,
  reducers: {
    runChosen(state, action: PayloadAction<string>) {
      state.run = action.payload;
      state.openFile = null;
    },
    fileOpened(state, action: PayloadAction<string>) {
      state.openFile = state.openFile === action.payload ? null : action.payload;
    },
    fileClosed(state) {
      state.openFile = null;
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(loadStudy.fulfilled, (state, action) => {
        state.study = action.payload;
        state.problem = null;
        const names = action.payload.runs.map((run) => run.name);
        if (state.run === null || !names.includes(state.run)) state.run = names[0] ?? null;
      })
      .addCase(loadStudy.rejected, (state, action) => {
        state.problem = action.error.message ?? "the study could not be read";
      })
      .addCase(loadFile.fulfilled, (state, action) => {
        state.texts[textId(action.meta.arg.run, action.meta.arg.key)] = action.payload;
      });
  },
});

export const { runChosen, fileOpened, fileClosed } = page.actions;

export const store = configureStore({ reducer: { page: page.reducer } });

export type RootState = ReturnType<typeof store.getState>;
export type AppDispatch = typeof store.dispatch;
export const useAppDispatch = useDispatch.withTypes<AppDispatch>();
export const useAppSelector = useSelector.withTypes<RootState>();
