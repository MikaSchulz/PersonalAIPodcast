/// <reference types="vitest/config" />
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  // Relative paths, so the same build loads in a browser and inside the iPhone app.
  base: "./",
  plugins: [react()],
  test: { environment: "jsdom", setupFiles: ["src/test/setup.ts"] },
});
