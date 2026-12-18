import { useState } from "react";
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../AuthContext";
import { ErrorBox } from "../components/ui";
import AuthShell from "../components/AuthShell";
import PasswordInput from "../components/PasswordInput";
import { t } from "../i18n";
import { ArrowIcon, LockIcon, MailIcon } from "../components/Icons";

// Demo account created by backend/seed.py (development only).
// Pharmacists and admins log in on the E-Pharma Panel instead (the Pharmacist tab).
const DEMO = [
  ["Customer", "customer@epharma.test", "Customer12345"],
];

export default function Login() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [remember, setRemember] = useState(true);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  // If a page sent us here ("log in to see your orders"), go back there afterwards.
  const from = location.state?.from;

  if (user && !busy) return <Navigate to="/" replace />;

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await login(email, password, remember);
      navigate(from || "/", { replace: true });
    } catch (err) {
      setError(err);
      setBusy(false);
    }
  };

  return (
    <AuthShell title={t("Welcome back")} lead={t("Log in to order medicines, compare pharmacies and track your deliveries.")}>
      {from && <div className="alert info">{t("Please log in to continue.")}</div>}
      <form onSubmit={submit}>
        <label>{t("E-mail")}
          <span className="field-icon"><MailIcon size={18} /><input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required autoComplete="email" autoFocus placeholder="you@example.com" /></span>
        </label>
        <label>{t("Password")}
          <span className="field-icon"><LockIcon size={18} /><PasswordInput value={password} onChange={(e) => setPassword(e.target.value)} required autoComplete="current-password" /></span>
        </label>
        <label className="check-row">
          <input type="checkbox" checked={remember} onChange={(e) => setRemember(e.target.checked)} />
          {t("Keep me logged in for 7 days")}
        </label>
        <ErrorBox error={error} />
        <button className="btn big wide auth-submit" disabled={busy}>{busy ? t("Logging in…") : <>{t("Log in")}<ArrowIcon size={18} /></>}</button>
      </form>
      <p className="auth-switch">{t("No account yet?")} <Link to="/register" state={location.state}>{t("Create an account")}</Link></p>
      <p className="auth-demo-line">
        <button type="button" className="link-btn" onClick={() => { setEmail(DEMO[0][1]); setPassword(DEMO[0][2]); }}>{t("Fill in the demo customer account")}</button>
      </p>
    </AuthShell>
  );
}
