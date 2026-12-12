import { reactRouter } from "@react-router/dev/vite";
import tailwindcss from "@tailwindcss/vite";
import path from "node:path";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [tailwindcss(), !process.env.VITEST && reactRouter()],
  resolve: {
    alias: { "~": path.resolve(__dirname, "app") },
  },
  server: {
    // In local dev the web app talks to `uvicorn app.main:app --port 8000` through this proxy.
    proxy: { "/api": "http://127.0.0.1:8000" },
  },
});
