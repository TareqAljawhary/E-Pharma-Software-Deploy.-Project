import { useState } from "react";
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";
import { register } from "../api";
import { useAuth } from "../AuthContext";
import { ErrorBox } from "../components/ui";
import AuthShell from "../components/AuthShell";
import PasswordInput from "../components/PasswordInput";
import { t } from "../i18n";
import { ArrowIcon, LockIcon, MailIcon, UserIcon } from "../components/Icons";

export default function Register() {
  const [form, setForm] = useState({ full_name: "", email: "", password: "", confirm: "" });
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });
  const mismatch = form.confirm.length > 0 && form.confirm !== form.password;

  if (user && !busy) return <Navigate to="/" replace />;

  const submit = async (e) => {
    e.preventDefault();
    if (form.password !== form.confirm) {
      setError(new Error(t("The two passwords are not the same.")));
      return;
    }
    setBusy(true);
    setError(null);
    try {
      // The account is saved in the database, then we log in with it straight away.
      await register({ full_name: form.full_name, email: form.email.trim(), password: form.password });
      await login(form.email, form.password, true);
      const welcome = t("Welcome, {name}! Your account is ready.", { name: form.full_name.trim().split(" ")[0] });
      navigate(location.state?.from || "/", { replace: true });
      // The shop layout (which shows toasts) mounts after this page, so send the toast a moment later.
      setTimeout(() => window.dispatchEvent(new CustomEvent("epharma:toast", { detail: welcome })), 300);
    } catch (err) {
      setError(err);
      setBusy(false);
    }
  };

  return (
    <AuthShell title={t("Create your account")} lead={t("It takes less than a minute. You stay logged in on this browser.")}>
      <form onSubmit={submit}>
        <label>{t("Full name")}
          <span className="field-icon"><UserIcon size={18} /><input value={form.full_name} onChange={set("full_name")} required minLength={2} maxLength={120} autoComplete="name" autoFocus /></span>
        </label>
        <label>{t("E-mail")}
          <span className="field-icon"><MailIcon size={18} /><input type="email" value={form.email} onChange={set("email")} required autoComplete="email" placeholder="you@example.com" /></span>
        </label>
        <label>{t("Password")} <span className="muted">{t("(at least 8 characters)")}</span>
          <span className="field-icon"><LockIcon size={18} /><PasswordInput value={form.password} onChange={set("password")} required minLength={8} maxLength={72} autoComplete="new-password" /></span>
        </label>
        <label>{t("Repeat password")}
          <span className="field-icon"><LockIcon size={18} /><PasswordInput value={form.confirm} onChange={set("confirm")} required minLength={8} maxLength={72} autoComplete="new-password" /></span>
        </label>
        {mismatch && <p className="field-error">{t("The two passwords are not the same.")}</p>}
        <ErrorBox error={error} />
        <button className="btn big wide auth-submit" disabled={busy || mismatch}>{busy ? t("Creating your account…") : <>{t("Create account")}<ArrowIcon size={18} /></>}</button>
      </form>
      <p className="auth-switch">{t("Already have an account?")} <Link to="/login" state={location.state}>{t("Log in")}</Link></p>
    </AuthShell>
  );
}
