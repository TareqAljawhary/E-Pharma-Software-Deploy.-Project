import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import * as api from "@shop/api";
import { ErrorBox, Status } from "@shop/components/ui";
import PharmacyMap from "@shop/components/PharmacyMap";
import { date, deliveryWindow, money, ORDER_STATUS, PHARMACY_STATUS } from "@shop/format";
import { t } from "@shop/i18n";
import { SHOP_URL } from "@shop/links";
import PharmacyFields, { checkFile, fromPharmacy } from "../components/PharmacyFields";
import { Page, StatCard } from "../components/PanelLayout";
import { usePharmacy } from "../PharmacyContext";

// The pharmacist's home in the panel. Until an admin verifies the pharmacy, only the application is shown.
export default function PharmacyHome() {
  const { pharmacy, setPharmacy, error } = usePharmacy();
  if (pharmacy === undefined) return <p className="muted">{t("Loading…")}</p>;
  if (!pharmacy || pharmacy.status === "REJECTED") return <Apply pharmacy={pharmacy} onDone={setPharmacy} error={error} />;
  if (pharmacy.status !== "APPROVED") return <Waiting pharmacy={pharmacy} />;
  return <Overview pharmacy={pharmacy} />;
}

function Waiting({ pharmacy: p }) {
  const suspended = p.status === "SUSPENDED";
  return (
    <Page title={p.name} subtitle={t("Your application")}>
    <div className="status-page">
      <Status map={PHARMACY_STATUS} value={p.status} />
      <div className={suspended ? "alert bad" : "alert warn"}>
        {suspended
          ? <><strong>{t("Your store is suspended.")}</strong> {t("Customers can't see your products. Reason from our team:")} <em>{p.admin_note}</em></>
          : <><strong>{t("Thank you, your application was sent.")}</strong> {t("Our team is checking your diploma, licence and address. Your store opens as soon as they approve it. Until then you can't add products or see orders.")}</>}
      </div>
      <div className="card">
        <dl className="store-facts">
          <div><dt>{t("Sent")}</dt><dd>{date(p.created_at)}</dd></div>
          <div><dt>{t("Licence number")}</dt><dd>{p.licence_number}</dd></div>
          <div><dt>{t("Address")}</dt><dd>{p.address}, {p.district} / {p.city}</dd></div>
          <div><dt>{t("Documents")}</dt><dd>{p.documents.map((d) => d.original_name).join(", ")}</dd></div>
        </dl>
      </div>
    </div>
    </Page>
  );
}

function Apply({ pharmacy, onDone, error: loadError }) {
  const [info, setInfo] = useState(() => fromPharmacy(pharmacy));
  const [files, setFiles] = useState({ diploma: null, licence: null, other: [] });
  const [error, setError] = useState(loadError);
  const [busy, setBusy] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    setError(null);
    if (info.latitude == null) return setError(new Error(t("Click the map to place your pharmacy.")));
    const bad = [files.diploma, files.licence, ...files.other].map(checkFile).find(Boolean);
    if (bad) return setError(new Error(bad));
    setBusy(true);
    try { onDone(await api.sellerApply(info, files)); } catch (err) { setError(err); setBusy(false); }
  };

  return (
    <Page title={pharmacy ? t("Apply again") : t("Register your pharmacy")}>
    <form className="sell-page" onSubmit={submit}>
      {pharmacy ? (
        <div className="alert bad"><strong>{t("Your application was not accepted.")}</strong> {t("Reason from our team:")} <em>{pharmacy.admin_note}</em> {t("Fix the details or upload new documents, then send it again.")}</div>
      ) : (
        <p className="muted lead">{t("Before you can sell, our team checks that you are a licensed pharmacist. Send your pharmacy's details and documents.")}</p>
      )}
      <PharmacyFields value={info} onChange={setInfo} files={files} onFiles={setFiles} existingDocs={pharmacy?.documents || []} />
      <ErrorBox error={error} />
      <button className="btn big" disabled={busy}>{busy ? t("Sending…") : t("Send application")}</button>
    </form>
    </Page>
  );
}

function Overview({ pharmacy }) {
  const [e, setE] = useState(null);
  const [orders, setOrders] = useState(null);
  const [error, setError] = useState(null);
  useEffect(() => {
    api.sellerEarnings().then(setE).catch(setError);
    api.sellerOrders().then(setOrders).catch(setError);
  }, []);

  return (
    <Page title={pharmacy.name} subtitle={<>{t("Verified pharmacy")}. <a href={`${SHOP_URL}/pharmacies/${pharmacy.id}`} target="_blank" rel="noreferrer">{t("See your store as customers see it")}</a></>}>
      <ErrorBox error={error} />
      {!e ? !error && <p className="muted">{t("Loading…")}</p> : (
        <>
          <div className="stat-grid">
            <StatCard label={t("Prescriptions to review")} value={e.waiting_prescriptions} to="/pharmacy/prescriptions"
              note={e.waiting_prescriptions ? t("Customers wait for your answer") : t("Nothing waiting")} tone={e.waiting_prescriptions ? "warn" : undefined} />
            <StatCard label={t("Open orders")} value={e.open_orders} to="/pharmacy/orders" note={t("E-Pharma collects and ships them")} />
            <StatCard label={t("Sales")} value={money(e.sales)} note={e.orders === 1 ? t("1 order sold") : t("{n} orders sold", { n: e.orders })} />
            <StatCard label={t("You receive")} value={money(e.payout)} note={t("After {rate}% commission ({amount})", { rate: Number(e.commission_rate), amount: money(e.commission) })} />
          </div>
          <section className="card table-card">
            <div className="table-card-head">
              <h2>{t("Latest orders")}</h2>
              <Link to="/pharmacy/orders">{t("All orders")}</Link>
            </div>
            {orders === null ? <p className="muted">{t("Loading…")}</p> : orders.length === 0 ? <p className="muted table-empty">{t("No orders yet.")}</p> : (
              <table className="table">
                <thead><tr><th>{t("Order")}</th><th>{t("Deliver to")}</th><th>{t("Total")}</th><th>{t("Status")}</th><th>{t("Expected")}</th></tr></thead>
                <tbody>
                  {orders.slice(0, 6).map((o) => (
                    <tr key={o.id}>
                      <td data-label={t("Order")}>#{o.id} <span className="muted small-text">{o.shipping_name || t("Customer #{id}", { id: o.user_id })}</span></td>
                      <td data-label={t("Deliver to")}>{o.shipping_city ? `${o.shipping_district} / ${o.shipping_city}` : "-"}</td>
                      <td data-label={t("Total")}>{money(o.subtotal ?? o.total)}</td>
                      <td data-label={t("Status")}><Status map={ORDER_STATUS} value={o.status} /></td>
                      <td data-label={t("Expected")}>{o.status === "DELIVERED" ? t("Done") : deliveryWindow(o.delivery_estimate)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </section>
        </>
      )}
    </Page>
  );
}

export function StoreDetails() {
  const { pharmacy, setPharmacy: onChange } = usePharmacy();
  const [form, setForm] = useState(() => fromPharmacy(pharmacy));
  const [error, setError] = useState(null);
  const [notice, setNotice] = useState("");
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });
  const save = async (e) => {
    e.preventDefault();
    setError(null); setNotice("");
    try {
      const { phone, district, address, latitude, longitude } = form;
      onChange(await api.sellerUpdateStore({ phone, district, address, latitude, longitude }));
      setNotice(t("Store details saved."));
    } catch (err) { setError(err); }
  };
  return (
    <form className="card narrow-form" onSubmit={save}>
      <p className="muted small-text">{t("Name: {name}. Licence: {licence}. To change these, contact our team: they need a new check.", { name: pharmacy.name, licence: pharmacy.licence_number })}</p>
      <div className="row-2">
        <label>{t("Pharmacy phone")}<input value={form.phone} onChange={set("phone")} required /></label>
        <label>{t("District (ilçe)")}<input value={form.district} onChange={set("district")} required minLength={2} /></label>
      </div>
      <label>{t("Address")}<input value={form.address} onChange={set("address")} required minLength={5} /></label>
      <p className="muted small-text">{t("Click the map to move your pin.")}</p>
      <PharmacyMap height={280} pick={{ lat: form.latitude, lng: form.longitude }}
        onPick={(loc) => setForm((f) => ({ ...f, latitude: loc.lat, longitude: loc.lng }))} />
      {notice && <div className="alert ok">{notice}</div>}
      <ErrorBox error={error} />
      <button className="btn">{t("Save changes")}</button>
    </form>
  );
}
