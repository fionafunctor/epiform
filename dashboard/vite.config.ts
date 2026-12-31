import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// The built page goes inside the Python package, where `epiform dashboard`
// looks for it. While developing (`npm run dev`), requests under /api go to
// a running `epiform dashboard`.
export default defineConfig({
  plugins: [react()],
  build: { outDir: "../python/epiform/dashboard/static", emptyOutDir: true },
  server: { proxy: { "/api": "http://127.0.0.1:8765" } },
});
