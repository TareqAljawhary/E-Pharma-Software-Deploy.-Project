import { useState } from "react";
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "@shop/AuthContext";
import { ErrorBox } from "@shop/components/ui";
import PasswordInput from "@shop/components/PasswordInput";
import Logo from "@shop/components/Logo";
import { LangSwitch, t } from "@shop/i18n";
import { SHOP_URL } from "@shop/links";

const HOME = { admin: "/admin", pharmacist: "/pharmacy" };
// Demo accounts created by backend/seed.py (development only).
const DEMO = [
  ["Pharmacist", "pharmacist@epharma.test", "Pharma12345"],
  ["Admin", "admin@epharma.test", "Admin12345"],
];

// The panel's own login: only pharmacists and admins get in (the backend checks it too).
export default function Login() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [remember, setRemember] = useState(true);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const from = useLocation().state?.from;

  if (user && !busy) return <Navigate to={HOME[user.role] || "/"} replace />;

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const u = await login(email, password, remember);
      const home = HOME[u.role];
      navigate(from && from.startsWith(home) ? from : home, { replace: true });
    } catch (err) {
      setError(err);
      setBusy(false);
    }
  };

  return (
    <div className="login-split">
      <aside className="login-brand">
        <img src="/images/pharmacist-consultation.jpg" alt="" className="login-brand-photo" width="1280" height="999" />
        <div className="login-brand-inner">
          <a href={SHOP_URL} className="login-brand-logo" aria-label={t("E-Pharma shop")}><Logo size={44} light tagline={false} /></a>
          <div className="login-brand-copy">
            <span className="login-brand-kicker">{t("Pharmacy management portal")}</span>
            <h2>{t("Manage your pharmacy, orders and prescriptions in one secure workspace.")}</h2>
            <dl>
              <div><dt>{t("Prescription review")}</dt><dd>{t("Check uploaded prescriptions before an order can be paid.")}</dd></div>
              <div><dt>{t("Order fulfilment")}</dt><dd>{t("Ship orders and follow each delivery across Türkiye.")}</dd></div>
              <div><dt>{t("Catalogue control")}</dt><dd>{t("Keep prices, stock levels and product photos accurate.")}</dd></div>
            </dl>
          </div>
          <p className="login-brand-credit">{t("Photo: Rhoda Baer, National Cancer Institute (public domain)")}</p>
        </div>
      </aside>

      <main className="login-main">
        <div className="login-top"><LangSwitch /></div>
        <div className="login-form-wrap">
          <div className="login-mobile-logo"><img src="/favicon.svg" alt="" width="40" height="40" /><span><strong>E-Pharma</strong> {t("Panel")}</span></div>
          <h1>{t("Welcome back")}</h1>
          <p className="muted login-lead">{t("Log in with your pharmacy or team account.")}</p>
          {from && <div className="alert info">{t("Please log in to continue.")}</div>}
          <form onSubmit={submit} className="login-form">
            <label>{t("E-mail")}<input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required autoComplete="email" autoFocus placeholder="name@pharmacy.com" /></label>
            <label>{t("Password")}<PasswordInput value={password} onChange={(e) => setPassword(e.target.value)} required autoComplete="current-password" /></label>
            <label className="check-row">
              <input type="checkbox" checked={remember} onChange={(e) => setRemember(e.target.checked)} />
              {t("Keep me logged in for 7 days")}
            </label>
            <ErrorBox error={error} />
            <button className="btn big wide" disabled={busy}>{busy ? t("Logging in…") : t("Log in")}</button>
          </form>

          <div className="login-divider"><span>{t("Demo accounts")}</span></div>
          <div className="login-demo">
            {DEMO.map(([label, em, pw]) => (
              <button key={em} type="button" className="login-demo-btn" onClick={() => { setEmail(em); setPassword(pw); }}>
                <strong>{t(label)}</strong><span>{em}</span>
              </button>
            ))}
          </div>

          <div className="login-links">
            <p>{t("New pharmacy?")} <Link to="/apply">{t("Apply to sell on E-Pharma")}</Link></p>
            <p>{t("Shopping for medicines?")} <a href={SHOP_URL}>{t("Go to the shop")}</a></p>
          </div>
        </div>
        <p className="login-foot muted">© {new Date().getFullYear()} E-Pharma</p>
      </main>
    </div>
  );
}
