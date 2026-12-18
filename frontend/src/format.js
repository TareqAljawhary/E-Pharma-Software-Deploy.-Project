import { locale, t } from "./i18n";

export const money = (v) => `${Number(v).toFixed(2)}\u00a0TL`; // no line break between number and TL
export const date = (v) => new Date(v).toLocaleString(locale(), { dateStyle: "medium", timeStyle: "short" });

// A label that is translated when it is read.
const L = (label, tone) => ({ get label() { return t(label); }, tone });

// Friendly labels and colours for order statuses.
export const ORDER_STATUS = {
  READY_FOR_PAYMENT: L("Ready for payment", "info"),
  AWAITING_PRESCRIPTION: L("Upload prescription", "warn"),
  PENDING_REVIEW: L("Pharmacist reviewing", "warn"),
  APPROVED: L("Approved, ready to pay", "ok"),
  REJECTED: L("Prescription rejected", "bad"),
  PAID: L("Paid by card", "ok"),
  CONFIRMED_COD: L("Confirmed, pay on delivery", "ok"),
  SHIPPED: L("On the way", "ok"),
  DELIVERED: L("Delivered", "ok"),
};

export const PAYMENT_LABEL = { get CARD() { return t("Credit / debit card"); }, get CASH_ON_DELIVERY() { return t("Cash on delivery"); } };

// "Thu 3 Dec"
export const day = (iso) =>
  new Date(iso + "T12:00:00").toLocaleDateString(locale(), { weekday: "short", day: "numeric", month: "short" });

// "Thu 3 Dec" or "Thu 3 Dec - Mon 7 Dec"
export const deliveryWindow = (est) =>
  !est ? "" : est.earliest === est.latest ? day(est.earliest) : `${day(est.earliest)} - ${day(est.latest)}`;

export const IMPORT_STATUS = {
  SUBMITTED: L("Submitted", "info"),
  IN_PROGRESS: L("In progress", "warn"),
  FULFILLED: L("Fulfilled", "ok"),
  REJECTED: L("Rejected", "bad"),
};

export const PHARMACY_STATUS = {
  PENDING: { get label() { return t("Waiting for verification"); }, tone: "warn" },
  APPROVED: { get label() { return t("Verified"); }, tone: "ok" },
  REJECTED: { get label() { return t("Rejected"); }, tone: "bad" },
  SUSPENDED: { get label() { return t("Suspended"); }, tone: "bad" },
};
