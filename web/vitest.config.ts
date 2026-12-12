import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

// Configuración de las pruebas de la web: jsdom, sin red ni servidor.
// Se corre con `npx --prefix web vitest run --root web`.
export default defineConfig({
  plugins: [react()],
  test: {
    environment: "jsdom",
    include: ["src/**/*.test.{ts,tsx}"],
    restoreMocks: true,
  },
});
