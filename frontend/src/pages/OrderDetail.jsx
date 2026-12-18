import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { getOrder, openPrescriptionFile, payOrder, uploadPrescription } from "../api";
import { ErrorBox, Status } from "../components/ui";
import CardForm, { cardPayload, EMPTY_CARD } from "../components/CardForm";
import DeliveryEstimate from "../components/DeliveryEstimate";
import ProductImage from "../components/ProductImage";
import useCategories from "../useCategories";
import useProductNames from "../useProductNames";
import { date, money, ORDER_STATUS, PAYMENT_LABEL } from "../format";
import { t } from "../i18n";

const MAX_BYTES = 5 * 1024 * 1024;

// Progress bar steps. Each step lists the statuses that mean "we are at this step".
const RX_STEPS = [
  ["Prescription", ["AWAITING_PRESCRIPTION"]],
  ["Review", ["PENDING_REVIEW", "REJECTED"]],
  ["Payment", ["APPROVED"]],
  ["Preparing", ["PAID", "CONFIRMED_COD"]],
  ["On the way", ["SHIPPED"]],
  ["Delivered", ["DELIVERED"]],
];
const PLAIN_STEPS = [
  ["Payment", ["READY_FOR_PAYMENT"]],
  ["Preparing", ["PAID", "CONFIRMED_COD"]],
  ["On the way", ["SHIPPED"]],
  ["Delivered", ["DELIVERED"]],
];

export default function OrderDetail() {
  const { id } = useParams();
  const [order, setOrder] = useState(null);
  const [error, setError] = useState(null);
  const [file, setFile] = useState(null);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");
  const [method, setMethod] = useState("CARD");
  const [card, setCard] = useState(EMPTY_CARD);
  const productName = useProductNames();
  const { nameOf } = useCategories();

  useEffect(() => {
    getOrder(id).then(setOrder).catch(setError);
  }, [id]);

  const run = async (fn, okText) => {
    setBusy(true);
    setError(null);
    setNotice("");
    try {
      setOrder(await fn());
      setNotice(okText);
      setFile(null);
      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch (e) {
      setError(e);
    } finally {
      setBusy(false);
    }
  };

  const onUpload = (e) => {
    e.preventDefault();
    if (!file) return;
    if (file.size > MAX_BYTES) return setError(new Error(t("The file is larger than 5 MB.")));
    run(() => uploadPrescription(order.id, file), t("Prescription uploaded. A pharmacist will review it soon."));
  };

  const onPay = (e) => {
    e.preventDefault();
    if (method === "CARD") {
      run(() => payOrder(order.id, { method: "CARD", card: cardPayload(card) }), t("Payment done. Thank you!"));
    } else {
      run(() => payOrder(order.id, { method: "CASH_ON_DELIVERY" }),
        t("Order confirmed. Please have the cash ready when the courier arrives."));
    }
  };

  if (!order) return error ? <ErrorBox error={error} /> : <p className="muted">{t("Loading…")}</p>;

  const steps = order.requires_prescription ? RX_STEPS : PLAIN_STEPS;
  const current = steps.findIndex(([, statuses]) => statuses.includes(order.status));
  const rejected = order.status === "REJECTED";
  const delivered = order.status === "DELIVERED";
  const canUpload = ["AWAITING_PRESCRIPTION", "REJECTED"].includes(order.status);
  const canPay = ["READY_FOR_PAYMENT", "APPROVED"].includes(order.status);
  const rx = order.prescription;
  const fixed = Boolean(order.payment_method);

  return (
    <>
      <Link to="/orders" className="back">← {t("My orders")}</Link>
      <div className="title-row">
        <h1>{t("Order #{id}", { id: order.id })}</h1>
        <Status map={ORDER_STATUS} value={order.status} />
      </div>
      <p className="muted">{t("Placed {date}", { date: date(order.created_at) })}
        {order.pharmacy_name && <>{". "}{t("Sold and sent by")} <Link to={`/pharmacies/${order.pharmacy_id}`}>{order.pharmacy_name}</Link></>}</p>

      <ol className="steps">
        {steps.map(([label], i) => (
          <li key={label} className={i < current || delivered ? "done" : i === current ? (rejected ? "bad" : "now") : ""}>
            {i === current && rejected ? t("Rejected") : t(label)}
          </li>
        ))}
      </ol>

      {notice && <div className="alert ok">{notice}</div>}
      <ErrorBox error={error} />

      <div className="card">
        <table className="table">
          <thead><tr><th>{t("Medicine")}</th><th>{t("Unit price")}</th><th>{t("Quantity")}</th><th>{t("Subtotal")}</th></tr></thead>
          <tbody>
            {order.items.map((it) => (
              <tr key={it.product_id}>
                <td data-label={t("Medicine")}><Link to={`/products/${it.product_id}`} className="item-with-thumb"><span className="thumb mini"><ProductImage product={productName.product(it.product_id)} categoryName={nameOf(productName.product(it.product_id).category_id)} /></span>{it.product_name || productName(it.product_id)}</Link></td>
                <td data-label={t("Unit price")}>{money(it.unit_price)}</td>
                <td data-label={t("Quantity")}>{it.quantity}</td>
                <td data-label={t("Subtotal")}>{money(Number(it.unit_price) * it.quantity)}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="cart-total">
          {order.delivery_fee != null && (Number(order.delivery_fee) > 0
            ? <span className="muted">{t("Products {a} + delivery {b}", { a: money(order.subtotal), b: money(order.delivery_fee) })}. </span>
            : <span className="muted">{t("Free delivery")}. </span>)}
          {t("Total:")} <strong>{money(order.total)}</strong>
        </div>
      </div>

      <section className="card">
        <h2>{t("Delivery")}</h2>
        {order.shipping_city ? (
          <p className="address">
            {order.shipping_name}, {order.shipping_phone}<br />
            {order.shipping_address}<br />
            {order.shipping_district} / {order.shipping_city}
          </p>
        ) : <p className="muted">{t("No address on this order.")}</p>}
        {delivered ? (
          <div className="alert ok">{t("Delivered on {date}.", { date: date(order.delivered_at) })}</div>
        ) : (
          <DeliveryEstimate
            estimate={order.delivery_estimate}
            label={fixed ? t("Expected delivery") : t("Expected delivery if you pay today")}
          />
        )}
        {order.payment_method && (
          <p className="pay-info">
            <span className="muted">{t("Payment:")}</span> {PAYMENT_LABEL[order.payment_method]}
            {order.card_last4 && ` (${order.card_brand} •••• ${order.card_last4})`}
            {order.payment_method === "CASH_ON_DELIVERY" &&
              (order.is_paid ? t(", paid to the courier") : t(", pay {amount} to the courier", { amount: money(order.total) }))}
          </p>
        )}
      </section>

      {order.requires_prescription && (
        <section className="card">
          <h2>{t("Prescription")}</h2>
          {rx && (
            <p>
              {t("Uploaded {date}.", { date: date(rx.uploaded_at) })}{" "}
              <button className="linkish" onClick={() => openPrescriptionFile(rx.id).catch(setError)}>{t("View file")}</button>
            </p>
          )}
          {rejected && rx?.review_note && <div className="alert bad">{t("Pharmacist's note:")} {rx.review_note}</div>}
          {order.status === "APPROVED" && rx?.review_note && <div className="alert ok">{t("Pharmacist's note:")} {rx.review_note}</div>}
          {order.status === "PENDING_REVIEW" && <p className="muted">{t("A pharmacist is checking your prescription. Payment unlocks after approval.")}</p>}
          {canUpload && (
            <form onSubmit={onUpload} className="upload-row">
              <input type="file" accept=".pdf,.png,application/pdf,image/png" onChange={(e) => setFile(e.target.files[0] || null)} aria-label={t("Prescription file")} />
              <button className="btn" disabled={!file || busy}>{rejected ? t("Upload again") : t("Upload prescription")}</button>
              <span className="muted small-text">{t("PDF or PNG, up to 5 MB")}</span>
            </form>
          )}
        </section>
      )}

      {canPay && (
        <form className="card" onSubmit={onPay}>
          <h2>{t("How would you like to pay?")}</h2>
          <div className="pay-options" role="radiogroup">
            <label className={`pay-option ${method === "CARD" ? "selected" : ""}`}>
              <input type="radio" name="method" value="CARD" checked={method === "CARD"} onChange={() => setMethod("CARD")} />
              <span><strong>{t("Credit / debit card")}</strong><br /><span className="muted small-text">Visa, Mastercard, Troy</span></span>
            </label>
            <label className={`pay-option ${method === "CASH_ON_DELIVERY" ? "selected" : ""}`}>
              <input type="radio" name="method" value="CASH_ON_DELIVERY" checked={method === "CASH_ON_DELIVERY"} onChange={() => setMethod("CASH_ON_DELIVERY")} />
              <span><strong>{t("Cash on delivery")}</strong><br /><span className="muted small-text">{t("Pay the courier when it arrives (kapıda ödeme)")}</span></span>
            </label>
          </div>
          {method === "CARD" ? (
            <CardForm card={card} onChange={setCard} />
          ) : (
            <p className="muted">{t("You pay {amount} in cash to the courier. Your order is prepared right after you confirm.", { amount: money(order.total) })}</p>
          )}
          <button className="btn" disabled={busy}>
            {busy ? t("Please wait…") : method === "CARD" ? t("Pay {amount}", { amount: money(order.total) }) : t("Confirm order")}
          </button>
        </form>
      )}
    </>
  );
}
