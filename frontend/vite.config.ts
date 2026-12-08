import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// Requests to /api are passed to the Python backend, so no CORS setup is needed
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": {
        target: "http://127.0.0.1:8000",
        rewrite: (path) => path.replace(/^\/api/, ""),
      },
    },
  },
});
