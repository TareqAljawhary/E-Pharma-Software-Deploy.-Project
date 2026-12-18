import React from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import App from "./App";
import { AuthProvider } from "@shop/AuthContext";
import { LangProvider } from "@shop/i18n";
import { PharmacyProvider } from "./PharmacyContext";
import "@shop/styles.css"; // the shop's buttons, forms, alerts and tables
import "./panel.css";       // the panel's own look: sidebar, top bar, summary cards, data tables

// Only pharmacists and admins can log in here. Customers use the shop (frontend/).
const PANEL_ROLES = ["pharmacist", "admin"];

ReactDOM.createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <BrowserRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
      <AuthProvider portal="panel" roles={PANEL_ROLES}>
        <PharmacyProvider>
          <LangProvider>{(lang) => <App key={lang} />}</LangProvider>
        </PharmacyProvider>
      </AuthProvider>
    </BrowserRouter>
  </React.StrictMode>
);
