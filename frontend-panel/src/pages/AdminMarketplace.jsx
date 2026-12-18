import { useEffect, useState } from "react";
import * as api from "@shop/api";
import { ErrorBox, Status } from "@shop/components/ui";
import PharmacyMap from "@shop/components/PharmacyMap";
import { date, money, PHARMACY_STATUS } from "@shop/format";
import { t } from "@shop/i18n";
import { StatCard } from "../components/PanelLayout";

const DOC_LABEL = { diploma: "Pharmacist diploma", licence: "Pharmacy licence", other: "Other document" };
const FILTERS = [["PENDING", "Waiting"], ["APPROVED", "Verified"], ["REJECTED", "Rejected"], ["SUSPENDED", "Suspended"], ["", "All"]];

// Verify pharmacists: check the documents and the location, then approve or reject.
export function PharmacyReview() {
  const [list, setList] = useState(null);
  const [filter, setFilter] = useState("PENDING");
  const [error, setError] = useState(null);
  const [notice, setNotice] = useState("");

  const load = () => api.adminPharmacies().then(setList).catch(setError);
  useEffect(() => { load(); }, []);

  const decide = async (p, status, note) => {
    setError(null); setNotice("");
    try {
      const updated = await api.adminDecidePharmacy(p.id, status, note);
      setList((l) => l.map((x) => (x.id === p.id ? updated : x)));
      setNotice(t(status === "APPROVED" ? "{name} is verified. Its store is open." : status === "REJECTED"
        ? "{name} was rejected. The pharmacist sees your reason." : "{name} is suspended. Its products are hidden.", { name: p.name }));
      return true;
    } catch (e) { setError(e); return false; }
  };

  const count = (s) => (list || []).filter((p) => p.status === s).length;
  const shown = (list || []).filter((p) => !filter || p.status === filter);

  return (
    <>
      <div className="chip-row" role="group" aria-label={t("Show")}>
        {FILTERS.map(([v, l]) => (
          <button key={v} className={filter === v ? "chip active" : "chip"} aria-pressed={filter === v} onClick={() => setFilter(v)}>
            {t(l)}{v && list ? ` (${count(v)})` : ""}
          </button>
        ))}
      </div>
      {notice && <div className="alert ok">{notice}</div>}
      <ErrorBox error={error} />
      {list === null ? <p className="muted">{t("Loading…")}</p> : shown.length === 0 ? (
        <div className="empty"><p>{filter === "PENDING" ? t("No applications are waiting.") : t("No pharmacies here.")}</p></div>
      ) : shown.map((p) => <PharmacyCase key={p.id} p={p} onDecide={decide} onError={setError} />)}
    </>
  );
}

function PharmacyCase({ p, onDecide, onError }) {
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const go = async (status) => {
    if (status !== "APPROVED" && !note.trim()) return onError(new Error(t("Write a short reason: the pharmacist will see it")));
    setBusy(true);
    if (await onDecide(p, status, note.trim())) setNote("");
    setBusy(false);
  };
  const phone = p.phone.replace(/^0(\d{3})(\d{3})(\d{2})(\d{2})$/, "0$1 $2 $3 $4");

  return (
    <article className="card pharmacy-case">
      <div className="title-row">
        <h2>{p.name}</h2>
        <Status map={PHARMACY_STATUS} value={p.status} />
      </div>
      <div className="case-grid">
        <dl className="store-facts">
          <div><dt>{t("Pharmacist")}</dt><dd>{p.owner_name || "-"} <span className="muted">{p.owner_email}</span></dd></div>
          <div><dt>{t("Licence number")}</dt><dd>{p.licence_number}</dd></div>
          <div><dt>{t("Phone")}</dt><dd>{phone}</dd></div>
          <div><dt>{t("Address")}</dt><dd>{p.address}, {p.district} / {p.city}</dd></div>
          <div><dt>{t("Applied")}</dt><dd>{date(p.created_at)}</dd></div>
          {p.reviewed_at && <div><dt>{t("Last decision")}</dt><dd>{date(p.reviewed_at)}{p.admin_note && <>: <em>{p.admin_note}</em></>}</dd></div>}
          <div><dt>{t("Documents")}</dt><dd>
            {p.documents.length === 0 ? t("None") : (
              <ul className="doc-list">
                {p.documents.map((d) => (
                  <li key={d.id}><button className="linkish" onClick={() => api.openAdminDocument(d.id).catch(onError)}>
                    {t(DOC_LABEL[d.kind] || "Other document")}</button> <span className="muted small-text">{d.original_name}</span></li>
                ))}
              </ul>
            )}
          </dd></div>
        </dl>
        <PharmacyMap pharmacies={[p]} selectedId={p.id} height={220} label={t("Where {name} is", { name: p.name })} />
      </div>
      <label>{t("Reason for the pharmacist")} <span className="muted">{t("(required to reject or suspend)")}</span>
        <textarea rows="2" value={note} onChange={(e) => setNote(e.target.value)} maxLength={1000}
          placeholder={t("e.g. The licence photo is not readable. Please upload a clearer copy.")} />
      </label>
      <div className="actions">
        {p.status !== "APPROVED" && <button className="btn" disabled={busy} onClick={() => go("APPROVED")}>{p.status === "PENDING" ? t("Approve and open store") : t("Approve again")}</button>}
        {p.status === "PENDING" && <button className="btn danger" disabled={busy} onClick={() => go("REJECTED")}>{t("Reject")}</button>}
        {p.status === "APPROVED" && <button className="btn danger" disabled={busy} onClick={() => go("SUSPENDED")}>{t("Suspend store")}</button>}
      </div>
    </article>
  );
}

// The platform's commission and every pharmacy's sales.
export function Sales() {
  const [data, setData] = useState(null);
  const [rate, setRate] = useState("");
  const [error, setError] = useState(null);
  const [notice, setNotice] = useState("");

  const load = () => api.adminSales().then((d) => { setData(d); setRate(String(Number(d.commission_rate))); }).catch(setError);
  useEffect(() => { load(); }, []);

  const save = async (e) => {
    e.preventDefault();
    setError(null); setNotice("");
    try {
      const r = await api.adminSetCommission(Number(rate).toFixed(2));
      setNotice(t("Commission is now {rate}% for new sales. Orders already paid keep their rate.", { rate: Number(r.rate) }));
      load();
    } catch (err) { setError(err); }
  };

  return (
    <>
      {notice && <div className="alert ok">{notice}</div>}
      <ErrorBox error={error} />
      {data && (
        <>
          <div className="stat-grid">
            <StatCard label={t("Sales")} value={money(data.sales)} note={t("{n} orders sold", { n: data.orders })} />
            <StatCard label={t("Platform commission")} value={money(data.commission)} note={t("{rate}% on new sales", { rate: Number(data.commission_rate) })} />
            <StatCard label={t("Delivery fees")} value={money(data.delivery_fees)} note={t("Paid by customers to E-Pharma")} />
            <StatCard label={t("Owed to pharmacies")} value={money(data.payout)} note={t("Sales minus commission")} />
          </div>
          <div className="card table-card">
            <div className="table-card-head"><h2>{t("Sales by pharmacy")}</h2></div>
            <table className="table">
              <thead><tr><th>{t("Pharmacy")}</th><th>{t("Status")}</th><th>{t("Orders")}</th><th>{t("Items sold")}</th><th>{t("Sales")}</th><th>{t("Commission")}</th><th>{t("Pharmacy receives")}</th></tr></thead>
              <tbody>
                {data.pharmacies.map((r) => (
                  <tr key={r.pharmacy_id}>
                    <td data-label={t("Pharmacy")}><strong>{r.pharmacy_name}</strong></td>
                    <td data-label={t("Status")}><Status map={PHARMACY_STATUS} value={r.status} /></td>
                    <td data-label={t("Orders")}>{r.orders}</td>
                    <td data-label={t("Items sold")}>{r.items_sold}</td>
                    <td data-label={t("Sales")}>{money(r.sales)}</td>
                    <td data-label={t("Commission")}>{money(r.commission)}</td>
                    <td data-label={t("Pharmacy receives")}>{money(r.payout)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <p className="table-foot muted">{t("Counts paid and cash-on-delivery orders, including shipped and delivered ones.")}</p>
          </div>
        </>
      )}
      <div className="settings-grid">
      <DeliveryFeeForm />
      <form className="card" onSubmit={save}>
        <h2>{t("Platform commission")}</h2>
        <p className="muted small-text">{t("The share of each sale E-Pharma keeps. It is fixed on an order when the customer pays.")}</p>
        <div className="inline-form">
          <label className="inline-label">{t("Commission (%)")}
            <input type="number" min="0" max="50" step="0.5" value={rate} onChange={(e) => setRate(e.target.value)} required />
          </label>
          <button className="btn small">{t("Save")}</button>
        </div>
      </form>
      </div>
    </>
  );
}

// E-Pharma's delivery fee, and the cart amount from which delivery is free.
function DeliveryFeeForm() {
  const [form, setForm] = useState({ fee: "", free_over: "" });
  const [error, setError] = useState(null);
  const [notice, setNotice] = useState("");
  useEffect(() => {
    api.adminDeliveryFee().then((d) => setForm({ fee: Number(d.fee).toFixed(2), free_over: String(Number(d.free_over)) })).catch(setError);
  }, []);
  const save = async (e) => {
    e.preventDefault();
    setError(null); setNotice("");
    try {
      const d = await api.adminSetDeliveryFee(Number(form.fee).toFixed(2), Number(form.free_over).toFixed(2));
      setNotice(t("Delivery now costs {fee} and is free from {free}. Orders already placed keep their fee.", { fee: money(d.fee), free: money(d.free_over) }));
    } catch (err) { setError(err); }
  };
  return (
    <form className="card" onSubmit={save}>
      <h2>{t("Delivery fee")}</h2>
      <p className="muted small-text">{t("E-Pharma collects the products from the pharmacies and ships them. The customer pays one fee per cart, unless the cart reaches the free-delivery amount.")}</p>
      <div className="inline-form">
        <label className="inline-label">{t("Fee (TL)")}
          <input type="number" min="0" max="1000" step="0.01" value={form.fee} onChange={(e) => setForm({ ...form, fee: e.target.value })} required />
        </label>
        <label className="inline-label">{t("Free from (TL)")}
          <input type="number" min="0" step="1" value={form.free_over} onChange={(e) => setForm({ ...form, free_over: e.target.value })} required />
        </label>
        <button className="btn small">{t("Save")}</button>
      </div>
      {notice && <div className="alert ok">{notice}</div>}
      <ErrorBox error={error} />
    </form>
  );
}
