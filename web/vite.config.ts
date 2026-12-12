import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

// /api va a FastAPI en desarrollo; en la demo FastAPI sirve web/dist (un solo proceso).
// envDir: el único .env vive en la raíz del repo (también las llaves VITE_*).
// UAK_PORT: cada worktree tiene su puerto; la API usa UAK_PORT y la web UAK_PORT + 1.
const puertoApi = Number(process.env.UAK_PORT ?? 8000);

export default defineConfig({
  plugins: [react(), tailwindcss()],
  envDir: "..",
  server: {
    port: process.env.UAK_PORT ? puertoApi + 1 : 5173,
    proxy: { "/api": `http://127.0.0.1:${puertoApi}` },
  },
  test: {
    environment: "jsdom",
    include: ["src/**/*.test.{ts,tsx}"],
  },
});
