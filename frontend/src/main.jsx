import React from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import App from "./App";
import { AuthProvider } from "./AuthContext";
import { CartProvider } from "./CartContext";
import { LangProvider } from "./i18n";
import "./styles.css";

// The shop is for customers (and guests). Pharmacists and admins use the E-Pharma Panel (frontend-panel/).
const SHOP_ROLES = ["customer"];

ReactDOM.createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <BrowserRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
      <AuthProvider portal="shop" roles={SHOP_ROLES}>
        <CartProvider>
          <LangProvider>{(lang) => <App key={lang} />}</LangProvider>
        </CartProvider>
      </AuthProvider>
    </BrowserRouter>
  </React.StrictMode>
);
