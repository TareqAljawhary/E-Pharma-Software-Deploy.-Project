import { useEffect, useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { myOrders } from "../api";
import { ErrorBox, Status } from "../components/ui";
import { date, deliveryWindow, money, ORDER_STATUS } from "../format";
import { t } from "../i18n";

export default function Orders() {
  const [orders, setOrders] = useState(null);
  const [error, setError] = useState(null);
  const split = useLocation().state?.split; // the cart just became several orders

  useEffect(() => {
    myOrders().then(setOrders).catch(setError);
  }, []);

  return (
    <>
      <h1>{t("My orders")}</h1>
      {split > 1 && <div className="alert ok">{t("Your cart became {n} orders, one per pharmacy. Open each order to pay or upload a prescription.", { n: split })}</div>}
      <ErrorBox error={error} />
      {orders === null ? (
        !error && <p className="muted">{t("Loading…")}</p>
      ) : orders.length === 0 ? (
        <div className="empty"><p>{t("No orders yet.")}</p><Link to="/">{t("Browse medicines")}</Link></div>
      ) : (
        <div className="card">
          <table className="table">
            <thead><tr><th>{t("Order")}</th><th>{t("Pharmacy")}</th><th>{t("Date")}</th><th>{t("Total")}</th><th>{t("Status")}</th><th>{t("Expected delivery")}</th><th></th></tr></thead>
            <tbody>
              {orders.map((o) => (
                <tr key={o.id}>
                  <td data-label={t("Order")}>#{o.id}</td>
                  <td data-label={t("Pharmacy")}>{o.pharmacy_name ? <Link to={`/pharmacies/${o.pharmacy_id}`}>{o.pharmacy_name}</Link> : "-"}</td>
                  <td data-label={t("Date")}>{date(o.created_at)}</td>
                  <td data-label={t("Total")}>{money(o.total)}</td>
                  <td data-label={t("Status")}><Status map={ORDER_STATUS} value={o.status} /></td>
                  <td data-label={t("Expected delivery")}>
                    {o.status === "DELIVERED" ? t("Delivered {date}", { date: date(o.delivered_at) }) : deliveryWindow(o.delivery_estimate)}
                  </td>
                  <td><Link to={`/orders/${o.id}`} className="btn ghost small">{t("Open")}</Link></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  );
}
