import { t } from "../i18n";
// Small shared pieces used by several pages.

export function Status({ map, value }) {
  const s = map[value] || { label: value, tone: "info" };
  return <span className={`status ${s.tone}`}>{s.label}</span>;
}

export function ErrorBox({ error }) {
  if (!error) return null;
  return <div className="alert bad" role="alert">{t(String(error.message || error))}</div>;
}

export function Rx() {
  return <span className="rx" title={t("Needs a prescription approved by a pharmacist")}>Rx</span>;
}
