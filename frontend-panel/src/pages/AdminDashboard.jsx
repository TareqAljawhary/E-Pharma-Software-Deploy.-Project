import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import * as api from "@shop/api";
import { ErrorBox, Status } from "@shop/components/ui";
import { date, money, ORDER_STATUS } from "@shop/format";
import { t } from "@shop/i18n";
import { Page, StatCard } from "../components/PanelLayout";

// The admin's start page: what needs attention now, from live data (nothing here is made up).
export default function AdminDashboard() {
  const [pharmacies, setPharmacies] = useState(null);
  const [sales, setSales] = useState(null);
  const [orders, setOrders] = useState(null);
  const [requests, setRequests] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    api.adminPharmacies().then(setPharmacies).catch(setError);
    api.adminSales().then(setSales).catch(setError);
    api.adminOrdersOf().then(setOrders).catch(setError);
    api.adminImportRequests().then(setRequests).catch(setError);
  }, []);

  const waiting = (pharmacies || []).filter((p) => p.status === "PENDING");
  const verified = (pharmacies || []).filter((p) => p.status === "APPROVED").length;
  const openRequests = (requests || []).filter((r) => r.status === "SUBMITTED" || r.status === "IN_PROGRESS").length;
  const toShip = (orders || []).filter((o) => ["PAID", "CONFIRMED_COD"].includes(o.status)).length;
  const latest = [...(orders || [])].sort((a, b) => b.id - a.id).slice(0, 6);

  return (
    <Page title={t("Dashboard")} subtitle={t("What needs your attention on the marketplace today.")}>
      <ErrorBox error={error} />
      <div className="stat-grid">
        <StatCard label={t("Applications waiting")} value={pharmacies ? waiting.length : "…"} to="/admin/pharmacies"
          note={pharmacies ? t("{n} pharmacies verified", { n: verified }) : ""} tone={waiting.length ? "warn" : undefined} />
        <StatCard label={t("Orders to ship")} value={orders ? toShip : "…"} to="/admin/orders"
          note={orders ? t("{n} orders in total", { n: orders.length }) : ""} />
        <StatCard label={t("Sales")} value={sales ? money(sales.sales) : "…"} to="/admin/sales"
          note={sales ? t("Commission {amount} ({rate}%)", { amount: money(sales.commission), rate: Number(sales.commission_rate) }) : ""} />
        <StatCard label={t("Open import requests")} value={requests ? openRequests : "…"} to="/admin/requests"
          note={requests ? t("{n} requests in total", { n: requests.length }) : ""} />
      </div>

      <div className="dash-grid">
        <section className="card table-card">
          <div className="table-card-head">
            <h2>{t("Pharmacies waiting for review")}</h2>
            <Link to="/admin/pharmacies">{t("All pharmacies")}</Link>
          </div>
          {pharmacies === null ? <p className="muted table-empty">{t("Loading…")}</p> : waiting.length === 0 ? (
            <p className="muted table-empty">{t("No applications are waiting.")}</p>
          ) : (
            <table className="table">
              <thead><tr><th>{t("Pharmacy")}</th><th>{t("City")}</th><th>{t("Applied")}</th><th></th></tr></thead>
              <tbody>
                {waiting.slice(0, 6).map((p) => (
                  <tr key={p.id}>
                    <td data-label={t("Pharmacy")}><strong>{p.name}</strong><div className="muted small-text">{p.owner_name}</div></td>
                    <td data-label={t("City")}>{p.district} / {p.city}</td>
                    <td data-label={t("Applied")}>{date(p.created_at)}</td>
                    <td><Link className="btn small" to="/admin/pharmacies">{t("Review")}</Link></td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>

        <section className="card table-card">
          <div className="table-card-head">
            <h2>{t("Latest orders")}</h2>
            <Link to="/admin/orders">{t("All orders")}</Link>
          </div>
          {orders === null ? <p className="muted table-empty">{t("Loading…")}</p> : latest.length === 0 ? (
            <p className="muted table-empty">{t("No orders.")}</p>
          ) : (
            <table className="table">
              <thead><tr><th>{t("Order")}</th><th>{t("Pharmacy")}</th><th>{t("Total")}</th><th>{t("Status")}</th></tr></thead>
              <tbody>
                {latest.map((o) => (
                  <tr key={o.id}>
                    <td data-label={t("Order")}>#{o.id} <span className="muted small-text">{o.shipping_name || ""}</span></td>
                    <td data-label={t("Pharmacy")}>{o.pharmacy_name || "-"}</td>
                    <td data-label={t("Total")}>{money(o.total)}</td>
                    <td data-label={t("Status")}><Status map={ORDER_STATUS} value={o.status} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>
      </div>
    </Page>
  );
}
