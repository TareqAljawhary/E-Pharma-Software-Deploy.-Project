import { fileURLToPath } from "node:url";
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// The E-Pharma Panel: the dashboards for pharmacies and admins, on its own address (http://localhost:5174).
// It talks to the same FastAPI backend as the shop and re-uses the shop's shared code
// (API calls, translations, map, product photos) through the "@shop" shortcut, so there is one copy of each.
const shopSrc = fileURLToPath(new URL("../frontend/src", import.meta.url));

export default defineConfig({
  plugins: [react()],
  publicDir: "../frontend/public", // logo, favicon and the 15 product photos
  resolve: {
    alias: { "@shop": shopSrc },
    // shared files must use this app's copy of React (two copies of React break the page)
    dedupe: ["react", "react-dom", "react-router-dom", "leaflet"],
  },
  // the dev server may read this folder and the shop's shared code, nothing else (not backend\.env)
  server: { port: 5174, strictPort: true, fs: { allow: [".", "../frontend/src", "../frontend/public"] } },
  preview: { port: 5174, strictPort: true },
});
