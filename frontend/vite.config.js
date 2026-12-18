import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// The React app runs on http://localhost:5173 (this address is already allowed by the backend's CORS setting).
export default defineConfig({
  plugins: [react()],
  server: { port: 5173, strictPort: true },
});
