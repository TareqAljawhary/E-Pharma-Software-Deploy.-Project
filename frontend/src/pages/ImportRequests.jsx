import { useEffect, useState } from "react";
import { createImportRequest, myImportRequests } from "../api";
import { ErrorBox, Status } from "../components/ui";
import { date, IMPORT_STATUS } from "../format";
import CitySelect from "../components/CitySelect";
import DeliveryEstimate from "../components/DeliveryEstimate";
import { t } from "../i18n";

const EMPTY = { medicine_name: "", active_ingredient: "", country_of_origin: "", quantity: 1, notes: "", city: "" };

export default function ImportRequests() {
  const [form, setForm] = useState(EMPTY);
  const [list, setList] = useState([]);
  const [error, setError] = useState(null);
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  useEffect(() => {
    myImportRequests().then(setList).catch(setError);
  }, []);

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    setNotice("");
    try {
      const body = { ...form, quantity: Number(form.quantity) };
      ["active_ingredient", "country_of_origin", "notes"].forEach((k) => { if (!body[k]) body[k] = null; });
      const created = await createImportRequest(body);
      setList([created, ...list]);
      setForm(EMPTY);
      setNotice(t("Request sent. You can follow its status below."));
    } catch (err) {
      setError(err);
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <h1>{t("Rare and foreign medicines")}</h1>
      <p className="muted">{t("Can't find a medicine in our catalogue? Ask us to import it and follow the status here.")}</p>
      <div className="two-col">
        <form className="card" onSubmit={submit}>
          <h2>{t("New request")}</h2>
          <label>{t("Medicine name")}<input value={form.medicine_name} onChange={set("medicine_name")} required maxLength={200} /></label>
          <label>{t("Active ingredient")} <span className="muted">{t("(optional)")}</span><input value={form.active_ingredient} onChange={set("active_ingredient")} maxLength={200} /></label>
          <label>{t("Country of origin")} <span className="muted">{t("(optional)")}</span><input value={form.country_of_origin} onChange={set("country_of_origin")} maxLength={100} /></label>
          <label>{t("Deliver to (city)")}<CitySelect value={form.city} onChange={(city) => setForm({ ...form, city })} required /></label>
          <label>{t("Quantity")}<input type="number" min="1" max="1000" value={form.quantity} onChange={set("quantity")} required /></label>
          <label>{t("Notes")} <span className="muted">{t("(optional)")}</span><textarea rows="3" value={form.notes} onChange={set("notes")} maxLength={2000} /></label>
          {notice && <div className="alert ok">{notice}</div>}
          <ErrorBox error={error} />
          <button className="btn wide" disabled={busy}>{busy ? t("Sending…") : t("Send request")}</button>
        </form>

        <section>
          <h2>{t("My requests")}</h2>
          {list.length === 0 ? <p className="muted">{t("No requests yet.")}</p> : list.map((r) => (
            <div key={r.id} className="card request">
              <div className="title-row">
                <strong>{r.medicine_name}</strong>
                <Status map={IMPORT_STATUS} value={r.status} />
              </div>
              <p className="muted small-text">
                #{r.id}, {t("{n} pcs", { n: r.quantity })}{r.country_of_origin ? t(", from {c}", { c: r.country_of_origin }) : ""}{r.city ? t(", to {c}", { c: r.city }) : ""}, {date(r.created_at)}
              </p>
              {r.admin_note && <p className="note">{t("Pharmacy:")} {r.admin_note}</p>}
              {r.delivery_estimate && <DeliveryEstimate estimate={r.delivery_estimate} />}
            </div>
          ))}
        </section>
      </div>
    </>
  );
}
