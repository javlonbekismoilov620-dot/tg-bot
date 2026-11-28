import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// Mini App API bilan bir domenda `/app/` ostida beriladi (FastAPI `MINIAPP_DIR`).
export default defineConfig({
  base: "/app/",
  plugins: [react(), tailwindcss()],
  build: {
    target: "es2020",
    sourcemap: false,
    chunkSizeWarningLimit: 600,
  },
  server: {
    // Lokal ishlab chiqish: `make api` (8000-port) ga proksi.
    proxy: { "/api": "http://localhost:8000" },
  },
});
