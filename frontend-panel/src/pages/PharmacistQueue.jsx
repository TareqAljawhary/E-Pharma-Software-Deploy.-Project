import { useEffect, useState } from "react";
import { openPrescriptionFile, prescriptionQueue, reviewOrder } from "@shop/api";
import { ErrorBox } from "@shop/components/ui";
import useProductNames from "@shop/useProductNames";
import { date, money } from "@shop/format";
import { t } from "@shop/i18n";

export default function PharmacistQueue() {
  const [queue, setQueue] = useState(null);
  const [error, setError] = useState(null);
  const [notice, setNotice] = useState("");
  const productName = useProductNames();

  const load = () => prescriptionQueue().then(setQueue).catch(setError);
  useEffect(() => { load(); }, []);

  const decide = async (order, approve, note) => {
    setError(null);
    setNotice("");
    try {
      await reviewOrder(order.id, approve, note);
      setNotice(approve ? t("Order #{id} approved.", { id: order.id }) : t("Order #{id} rejected.", { id: order.id }));
      setQueue((q) => q.filter((o) => o.id !== order.id));
    } catch (e) {
      setError(e);
    }
  };

  return (
    <>
      <div className="toolbar-row">
        <span className="muted">{queue ? (queue.length === 1 ? t("1 order waiting") : t("{n} orders waiting", { n: queue.length })) : ""}</span>
        <button className="btn ghost small" onClick={load}>{t("Refresh")}</button>
      </div>
      {notice && <div className="alert ok">{notice}</div>}
      <ErrorBox error={error} />
      {queue === null ? <p className="muted">{t("Loading…")}</p> : queue.length === 0 ? (
        <div className="empty"><p>{t("Nothing to review right now.")}</p></div>
      ) : queue.map((o) => (
        <ReviewCard key={o.id} order={o} productName={productName} onDecide={decide} onError={setError} />
      ))}
    </>
  );
}

function ReviewCard({ order, productName, onDecide, onError }) {
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const rx = order.prescription;

  const go = async (approve) => {
    if (!approve && !note.trim()) return onError(new Error(t("Write a note to the customer when rejecting.")));
    setBusy(true);
    await onDecide(order, approve, note.trim());
    setBusy(false);
  };

  return (
    <article className="card review">
      <div className="title-row">
        <h2>{t("Order #{id}", { id: order.id })}</h2>
        <span className="muted small-text">{order.shipping_name || t("Customer #{id}", { id: order.user_id })}, {date(order.created_at)}</span>
      </div>
      <ul className="items">
        {order.items.map((it) => (
          <li key={it.product_id}>{it.quantity} × {it.product_name || productName(it.product_id)} <span className="muted">({money(it.unit_price)})</span></li>
        ))}
      </ul>
      {rx && (
        <p>
          {t("Prescription uploaded {date}.", { date: date(rx.uploaded_at) })}{" "}
          <button className="linkish" onClick={() => openPrescriptionFile(rx.id).catch(onError)}>{t("Open file ({type})", { type: rx.mime_type })}</button>
        </p>
      )}
      <label>{t("Note to customer")} <span className="muted">{t("(required when rejecting)")}</span>
        <textarea rows="2" value={note} onChange={(e) => setNote(e.target.value)} maxLength={1000} />
      </label>
      <div className="actions">
        <button className="btn" disabled={busy} onClick={() => go(true)}>{t("Approve")}</button>
        <button className="btn danger" disabled={busy} onClick={() => go(false)}>{t("Reject")}</button>
      </div>
    </article>
  );
}
