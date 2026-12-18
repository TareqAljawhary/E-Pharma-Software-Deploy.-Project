// The two websites of E-Pharma:
//   the shop (customers)                  http://localhost:5173  (this folder: frontend/)
//   the E-Pharma Panel (pharmacies, admin) http://localhost:5174  (folder: frontend-panel/)
// Change them in a .env file (VITE_SHOP_URL / VITE_PANEL_URL) when the sites run somewhere else.
export const SHOP_URL = (import.meta.env.VITE_SHOP_URL || "http://localhost:5173").replace(/\/$/, "");
export const PANEL_URL = (import.meta.env.VITE_PANEL_URL || "http://localhost:5174").replace(/\/$/, "");
