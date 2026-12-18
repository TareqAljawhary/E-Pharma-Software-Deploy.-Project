import { useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { registerPharmacy } from "@shop/api";
import { useAuth } from "@shop/AuthContext";
import { ErrorBox } from "@shop/components/ui";
import PasswordInput from "@shop/components/PasswordInput";
import Logo from "@shop/components/Logo";
import { LangSwitch, t } from "@shop/i18n";
import { SHOP_URL } from "@shop/links";
import PharmacyFields, { checkFile, EMPTY_PHARMACY } from "../components/PharmacyFields";
import { usePharmacy } from "../PharmacyContext";

// "Open your pharmacy store": a new pharmacist makes an account and applies in one step.
// The store opens after an admin checks the documents. Linked from the shop's footer and the panel login.
export default function Apply() {
  const { user, login } = useAuth();
  const { reload } = usePharmacy();
  const navigate = useNavigate();
  const [account, setAccount] = useState({ full_name: "", email: "", password: "" });
  const [info, setInfo] = useState(EMPTY_PHARMACY);
  const [files, setFiles] = useState({ diploma: null, licence: null, other: [] });
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const set = (k) => (e) => setAccount({ ...account, [k]: e.target.value });

  if (user && !busy) return <Navigate to="/" replace />;

  const submit = async (e) => {
    e.preventDefault();
    setError(null);
    if (info.latitude == null) return setError(new Error(t("Click the map to place your pharmacy.")));
    const bad = [files.diploma, files.licence, ...files.other].map(checkFile).find(Boolean);
    if (bad) return setError(new Error(bad));
    setBusy(true);
    try {
      await registerPharmacy({ ...account, email: account.email.trim() }, info, files);
      await login(account.email, account.password, true);
      await reload();
      navigate("/pharmacy", { replace: true });
    } catch (err) {
      setError(err);
      setBusy(false);
    }
  };

  return (
    <div className="apply-page">
    <header className="apply-top">
      <a href={SHOP_URL} className="brand" aria-label={t("E-Pharma shop")}><Logo size={40} /></a>
      <div className="actions"><LangSwitch /><Link to="/login" className="btn outline small">{t("Log in")}</Link></div>
    </header>
    <form className="sell-page" onSubmit={submit}>
      <h1 className="page-title">{t("Open your pharmacy store")}</h1>
      <p className="muted lead">{t("Sell your products to customers near you. Our team checks your diploma, licence and address first; your store opens when they approve it.")}</p>

      <fieldset className="card form-section">
        <legend><h2>{t("Your account")}</h2></legend>
        <div className="row-2">
          <label>{t("Pharmacist's full name")}<input value={account.full_name} onChange={set("full_name")} required minLength={2} maxLength={120} autoComplete="name" /></label>
          <label>{t("E-mail")}<input type="email" value={account.email} onChange={set("email")} required autoComplete="email" /></label>
        </div>
        <label>{t("Password")} <span className="muted">{t("(at least 8 characters)")}</span>
          <PasswordInput value={account.password} onChange={set("password")} required minLength={8} maxLength={72} autoComplete="new-password" />
        </label>
      </fieldset>

      <PharmacyFields value={info} onChange={setInfo} files={files} onFiles={setFiles} />

      <ErrorBox error={error} />
      <div className="actions">
        <button className="btn big" disabled={busy}>{busy ? t("Sending…") : t("Send application")}</button>
        <span className="muted small-text">{t("Already applied?")} <Link to="/login">{t("Log in")}</Link></span>
      </div>
    </form>
    </div>
  );
}
