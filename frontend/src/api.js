// All calls to the FastAPI backend go through this file.
// Each function matches one backend route (see http://localhost:8000/docs).

export const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

// Photos the admin uploads are stored by the backend (address starts with /media/), so they
// must be loaded from the backend. The 15 built-in photos (/products/...) come from the frontend.
export const imageSrc = (url) => (url && url.startsWith("/media/") ? API_URL + url : url);

// The login token. "Keep me logged in" stores it in localStorage (survives closing the browser);
// otherwise sessionStorage (survives a page refresh, but is forgotten when the browser closes).
const TOKEN_KEY = "epharma_token";
export const getToken = () => localStorage.getItem(TOKEN_KEY) || sessionStorage.getItem(TOKEN_KEY);
export const setToken = (t, remember = true) => {
  localStorage.removeItem(TOKEN_KEY);
  sessionStorage.removeItem(TOKEN_KEY);
  if (t) (remember ? localStorage : sessionStorage).setItem(TOKEN_KEY, t);
};

// Turn a FastAPI error ({"detail": "..."} or a list of validation errors) into one readable sentence.
function errorMessage(data, status) {
  const d = data && data.detail;
  if (typeof d === "string") return d;
  if (Array.isArray(d)) {
    // Pydantic messages look like "Value error, Card number is not valid": keep the useful part.
    return d
      .map((e) => {
        const msg = String(e.msg || "").replace(/^Value error, /, "");
        const field = (e.loc || []).slice(1).filter((x) => typeof x === "string").pop();
        return e.type === "value_error" || !field ? msg : `${field.replace(/_/g, " ")}: ${msg}`;
      })
      .join("; ");
  }
  return `Request failed (${status})`;
}

async function request(path, { method = "GET", body, form, raw } = {}) {
  const headers = {};
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;

  let payload;
  if (form) payload = form; // FormData or URLSearchParams: the browser sets Content-Type
  else if (body !== undefined) {
    headers["Content-Type"] = "application/json";
    payload = JSON.stringify(body);
  }

  let res;
  try {
    res = await fetch(API_URL + path, { method, headers, body: payload });
  } catch {
    throw new Error(`Cannot reach the backend at ${API_URL}. Is uvicorn running? If it is, look at its terminal for an error.`);
  }
  if (res.status === 401 && token) {
    setToken(null);
    window.dispatchEvent(new Event("epharma:logout"));
  }
  if (!res.ok) {
    const data = await res.json().catch(() => null);
    const err = new Error(errorMessage(data, res.status));
    err.status = res.status;
    throw err;
  }
  if (raw) return res;
  if (res.status === 204) return null;
  return res.json();
}

const qs = (params) => {
  const p = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => v !== "" && v !== undefined && v !== null && p.set(k, v));
  const s = p.toString();
  return s ? `?${s}` : "";
};

// ---- auth ----
// portal = "shop" (customer website, customers only) or "panel" (E-Pharma Panel, pharmacists and admins only).
export const login = (email, password, remember = true, portal) => {
  const form = new URLSearchParams({ username: email.trim(), password, remember: remember ? "true" : "false" });
  if (portal) form.set("portal", portal);
  return request("/auth/login", { method: "POST", form });
};
export const register = (data) => request("/auth/register", { method: "POST", body: data });
export const me = () => request("/auth/me");
export const updateMe = (full_name) => request("/auth/me", { method: "PATCH", body: { full_name } });
export const changePassword = (current_password, new_password) =>
  request("/auth/change-password", { method: "POST", body: { current_password, new_password } });

// ---- catalogue ----
export const listProducts = (params = {}) => request("/products" + qs(params));
export const getProduct = (id) => request(`/products/${id}`);
export const listCategories = () => request("/categories");

// ---- AI assistant ----
// history = earlier [{question, answer}] of this chat, so follow-up questions ("and for children?") work.
export const askAssistant = (productId, question, history = []) =>
  request("/assistant/ask", { method: "POST", body: { product_id: productId, question, history } });
// Site-wide chat: { answer, disclaimer, is_emergency, source, products: [{id, name, price, image_url, ...}] }
export const chatAssistant = (message, history = []) =>
  request("/assistant/chat", { method: "POST", body: { message, history } });
// { mode: "ai" | "offline", model } : is Claude switched on in the backend?
export const assistantStatus = () => request("/assistant/status");

// ---- orders (customer) ----
export const checkout = (items, shipping) => request("/orders/checkout", { method: "POST", body: { items, shipping } });
export const myOrders = () => request("/orders");
export const getOrder = (id) => request(`/orders/${id}`);
// payment = { method: "CARD", card: {...} } or { method: "CASH_ON_DELIVERY" }
export const payOrder = (id, payment) => request(`/orders/${id}/pay`, { method: "POST", body: payment });

// ---- delivery (Türkiye) ----
export const deliveryCities = () => request("/delivery/cities");
// { fee, free_over }: E-Pharma's delivery fee, free when the cart reaches free_over (TL).
export const deliveryFee = () => request("/delivery/fee");
export const deliveryEstimate = (city, orderType = "normal") =>
  request("/delivery/estimate" + qs({ city, order_type: orderType }));
export const uploadPrescription = (id, file) => {
  const form = new FormData();
  form.append("file", file);
  return request(`/orders/${id}/prescription`, { method: "POST", form });
};

// ---- rare / foreign medicine requests (customer) ----
export const createImportRequest = (data) => request("/import-requests", { method: "POST", body: data });
export const myImportRequests = () => request("/import-requests");

// ---- pharmacist ----
export const prescriptionQueue = () => request("/prescriptions/queue");
export const reviewOrder = (orderId, approve, note) =>
  request(`/prescriptions/orders/${orderId}/review`, { method: "POST", body: { approve, note: note || null } });

// Opens a prescription file in a new tab (the file needs the login token, so we download it first).
export async function openPrescriptionFile(prescriptionId) {
  const win = window.open("", "_blank");
  try {
    const res = await request(`/prescriptions/${prescriptionId}/file`, { raw: true });
    const url = URL.createObjectURL(await res.blob());
    if (win) win.location.href = url;
    else window.location.href = url;
  } catch (e) {
    if (win) win.close();
    throw e;
  }
}

// ---- admin ----
export const adminImportRequests = () => request("/admin/import-requests");
export const adminUpdateImport = (id, status, admin_note) =>
  request(`/admin/import-requests/${id}`, { method: "PATCH", body: { status, admin_note: admin_note || null } });
export const adminOrders = (status) => request("/admin/orders" + qs({ status }));
export const adminShipOrder = (id) => request(`/admin/orders/${id}/ship`, { method: "POST" });
export const adminDeliverOrder = (id) => request(`/admin/orders/${id}/deliver`, { method: "POST" });
export const adminAuditLogs = (limit = 100) => request(`/admin/audit-logs?limit=${limit}`);
export const adminProducts = () => request("/admin/products");
// Admins only see products; each pharmacy changes its own (see seller* below).
export const adminCreateCategory = (name) => request("/admin/categories", { method: "POST", body: { name } });
// User accounts and roles (admin only). role: "customer" | "pharmacist" | "admin"
export const adminUsers = (params = {}) => request("/admin/users" + qs(params));
export const adminCreateUser = (data) => request("/admin/users", { method: "POST", body: data });
export const adminUpdateUser = (id, data) => request(`/admin/users/${id}`, { method: "PATCH", body: data });
export const adminCreatePharmacist = (data) => request("/admin/pharmacists", { method: "POST", body: data });
export const adminDeactivatePharmacist = (id) => request(`/admin/pharmacists/${id}/deactivate`, { method: "POST" });

// ---- marketplace: pharmacies, offers ----
// The shop: each medicine once, with its cheapest offer, the lowest price and how many pharmacies sell it.
export const listCatalogue = (params = {}) => request("/catalogue" + qs(params));
// Every verified pharmacy selling this medicine (cheapest first).
export const productOffers = (id) => request(`/products/${id}/offers`);
export const listPharmacies = () => request("/pharmacies");
export const getPharmacy = (id) => request(`/pharmacies/${id}`);
// A cart with products from several pharmacies becomes one order per pharmacy.
export const checkoutSplit = (items, shipping) =>
  request("/orders/checkout-split", { method: "POST", body: { items, shipping } });

// ---- seller (pharmacist) ----
const pharmacyForm = (info, files = {}) => {
  const form = new FormData();
  Object.entries(info).forEach(([k, v]) => v !== undefined && v !== null && form.append(k, v));
  if (files.diploma) form.append("diploma", files.diploma);
  if (files.licence) form.append("licence", files.licence);
  (files.other || []).forEach((f) => form.append("other", f));
  return form;
};
// Public: new pharmacist account + pharmacy application (stays pending until an admin approves).
export const registerPharmacy = (account, info, files) =>
  request("/seller/register", { method: "POST", form: pharmacyForm({ ...account, ...info }, files) });
export const sellerApply = (info, files) => request("/seller/apply", { method: "POST", form: pharmacyForm(info, files) });
export const sellerMe = () => request("/seller/me");
export const sellerUpdateStore = (info) => request("/seller/pharmacy", { method: "PATCH", form: pharmacyForm(info) });
export const sellerProducts = () => request("/seller/products");
export const sellerCreateProduct = (data) => request("/seller/products", { method: "POST", body: data });
export const sellerUpdateProduct = (id, data) => request(`/seller/products/${id}`, { method: "PATCH", body: data });
export const sellerUploadProductImage = (id, file, credit) => {
  const form = new FormData();
  form.append("file", file);
  if (credit) form.append("image_credit", credit);
  return request(`/seller/products/${id}/image`, { method: "POST", form });
};
export const sellerRemoveProductImage = (id) => request(`/seller/products/${id}/image`, { method: "DELETE" });
export const sellerOrders = (status) => request("/seller/orders" + qs({ status }));
export const sellerEarnings = () => request("/seller/earnings");

// ---- admin: marketplace ----
export const adminPharmacies = () => request("/admin/pharmacies");
export const adminDecidePharmacy = (id, status, note) =>
  request(`/admin/pharmacies/${id}/decision`, { method: "POST", body: { status, note: note || null } });
export const adminCommission = () => request("/admin/commission");
export const adminSetCommission = (rate) => request("/admin/commission", { method: "PUT", body: { rate } });
export const adminSales = () => request("/admin/sales");
export const adminDeliveryFee = () => request("/admin/delivery-fee");
export const adminSetDeliveryFee = (fee, free_over) => request("/admin/delivery-fee", { method: "PUT", body: { fee, free_over } });
export const adminOrdersOf = (params = {}) => request("/admin/orders" + qs(params));

// Opens a private file (prescription or pharmacy document) that needs the login token.
export async function openPrivateFile(path) {
  const win = window.open("", "_blank");
  try {
    const res = await request(path, { raw: true });
    const url = URL.createObjectURL(await res.blob());
    if (win) win.location.href = url;
    else window.location.href = url;
  } catch (e) {
    if (win) win.close();
    throw e;
  }
}
export const openAdminDocument = (id) => openPrivateFile(`/admin/pharmacy-documents/${id}/file`);
export const openMyDocument = (id) => openPrivateFile(`/seller/documents/${id}/file`);
