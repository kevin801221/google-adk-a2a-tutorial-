import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import path from "node:path";

// 開發時 proxy /api 與 /a2a 到本地 FastAPI
export default defineConfig({
  plugins: [react()],
  build: {
    outDir: path.resolve(__dirname, "../app/static"),
    emptyOutDir: true,
  },
  server: {
    port: 5173,
    proxy: {
      "/api": "http://localhost:8080",
      "/a2a": "http://localhost:8080",
    },
  },
});
