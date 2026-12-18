import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { changePassword, updateMe } from "../api";
import { useAuth } from "../AuthContext";
import { ErrorBox } from "../components/ui";
import PasswordInput from "../components/PasswordInput";
import { locale, t } from "../i18n";

const ROLE = { customer: "Customer", pharmacist: "Pharmacist", admin: "Administrator" };

// "My account": see your details, change your name or password, log out.
export default function Account() {
  const { user, setUser, logout } = useAuth();
  const navigate = useNavigate();
  const [name, setName] = useState(user.full_name);
  const [nameMsg, setNameMsg] = useState(null);
  const [nameErr, setNameErr] = useState(null);
  const [pw, setPw] = useState({ current: "", next: "", confirm: "" });
  const [pwMsg, setPwMsg] = useState(null);
  const [pwErr, setPwErr] = useState(null);
  const [busy, setBusy] = useState(false);

  const saveName = async (e) => {
    e.preventDefault();
    setNameErr(null); setNameMsg(null); setBusy(true);
    try {
      const u = await updateMe(name);
      setUser(u);
      setName(u.full_name);
      setNameMsg(t("Your name was saved."));
    } catch (err) { setNameErr(err); } finally { setBusy(false); }
  };

  const savePassword = async (e) => {
    e.preventDefault();
    setPwErr(null); setPwMsg(null);
    if (pw.next !== pw.confirm) { setPwErr(new Error(t("The two new passwords are not the same."))); return; }
    setBusy(true);
    try {
      await changePassword(pw.current, pw.next);
      setPw({ current: "", next: "", confirm: "" });
      setPwMsg(t("Your password was changed. Use the new one next time you log in."));
    } catch (err) { setPwErr(err); } finally { setBusy(false); }
  };

  const since = user.created_at ? new Date(user.created_at + (user.created_at.endsWith("Z") ? "" : "Z")).toLocaleDateString(locale()) : null;

  return (
    <div className="account-page">
      <div className="account-hero card">
        <span className="avatar big">{user.full_name.slice(0, 1).toUpperCase()}</span>
        <div>
          <h1>{user.full_name}</h1>
          <p className="muted">{user.email}, {ROLE[user.role] ? t(ROLE[user.role]) : user.role}{since ? t(", member since {d}", { d: since }) : ""}</p>
        </div>
        <button className="btn outline" onClick={() => { navigate("/"); logout(); }}>{t("Log out")}</button>
      </div>

      {user.role === "customer" && (
        <div className="account-links">
          <Link to="/orders" className="card account-link"><strong>{t("My orders")}</strong><span className="muted">{t("Track orders, upload prescriptions, pay")}</span></Link>
          <Link to="/requests" className="card account-link"><strong>{t("Rare medicine requests")}</strong><span className="muted">{t("Ask for a medicine we don't stock")}</span></Link>
          <Link to="/cart" className="card account-link"><strong>{t("Cart")}</strong><span className="muted">{t("Finish your order")}</span></Link>
        </div>
      )}

      <div className="account-grid">
        <form className="card" onSubmit={saveName}>
          <h2>{t("Your details")}</h2>
          <label>{t("Full name")}<input value={name} onChange={(e) => setName(e.target.value)} required minLength={2} maxLength={120} /></label>
          <label>{t("E-mail")}<input value={user.email} disabled /></label>
          <p className="muted small-text">{t("The e-mail is your login name, so it can't be changed here.")}</p>
          {nameMsg && <div className="alert ok">{nameMsg}</div>}
          <ErrorBox error={nameErr} />
          <button className="btn" disabled={busy || name.trim() === user.full_name}>{t("Save name")}</button>
        </form>

        <form className="card" onSubmit={savePassword}>
          <h2>{t("Change password")}</h2>
          <label>{t("Current password")}<PasswordInput value={pw.current} onChange={(e) => setPw({ ...pw, current: e.target.value })} required autoComplete="current-password" /></label>
          <label>{t("New password")} <span className="muted">{t("(at least 8 characters)")}</span>
            <PasswordInput value={pw.next} onChange={(e) => setPw({ ...pw, next: e.target.value })} required minLength={8} maxLength={72} autoComplete="new-password" />
          </label>
          <label>{t("Repeat new password")}
            <PasswordInput value={pw.confirm} onChange={(e) => setPw({ ...pw, confirm: e.target.value })} required minLength={8} maxLength={72} autoComplete="new-password" />
          </label>
          {pwMsg && <div className="alert ok">{pwMsg}</div>}
          <ErrorBox error={pwErr} />
          <button className="btn" disabled={busy}>{t("Change password")}</button>
        </form>
      </div>
    </div>
  );
}
