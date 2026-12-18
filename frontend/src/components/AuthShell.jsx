import { Link } from "react-router-dom";
import { LangSwitch, t } from "../i18n";
import Logo from "./Logo";

// Simple frame for the customer login and sign-up pages: logo and language switch on top, then the form.
// Pharmacists and admins use the E-Pharma Panel, which has its own login.
export default function AuthShell({ title, lead, children }) {
  return (
    <main className="auth-page">
      <header className="auth-top">
        <Link to="/" className="auth-home" aria-label={t("E-Pharma home")}><Logo size={44} /></Link>
        <LangSwitch />
      </header>
      <div className="auth-card">
        <h1>{title}</h1>
        <p className="auth-lead">{lead}</p>
        {children}
      </div>
      <footer className="auth-foot">
        <p>{t("© {year} E-Pharma", { year: new Date().getFullYear() })}</p>
        <Link to="/">{t("Back to the shop")}</Link>
      </footer>
    </main>
  );
}
