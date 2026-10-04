import { defineConfig } from "vite";

// The Rust app serves the panel and the WebSocket on 127.0.0.1:LS_PORT.
// Proxying them lets the face run in an ordinary browser tab during
// development (`ls-tool headless` + `npm run dev`).
const port = Number(process.env.LS_PORT ?? 47800);
const backend = `http://127.0.0.1:${port}`;

export default defineConfig({
  clearScreen: false,
  server: {
    port: 1420,
    strictPort: true,
    host: "127.0.0.1",
    // Cargo's target folder holds locked files on Windows while the app runs.
    watch: { ignored: ["**/src-tauri/**"] },
    proxy: {
      "/api": backend,
      "/ws": { target: backend.replace("http", "ws"), ws: true },
    },
  },
  build: {
    target: "es2022",
    outDir: "dist",
    emptyOutDir: true,
  },
});
