import { useEffect, useRef, useState } from "react";
import * as api from "@shop/api";
import ProductImage from "@shop/components/ProductImage";
import { ErrorBox, Rx, Status } from "@shop/components/ui";
import PasswordInput from "@shop/components/PasswordInput";
import { useAuth } from "@shop/AuthContext";
import { date, deliveryWindow, IMPORT_STATUS, money, ORDER_STATUS, PAYMENT_LABEL, PHARMACY_STATUS } from "@shop/format";
import { t } from "@shop/i18n";
import { SearchIcon } from "../components/PanelIcons";

// The admin's screens (and the product and order tables a pharmacist shares with the admin).
// Each one is its own page in the panel's sidebar (see App.jsx).

export function Imports() {
  const [list, setList] = useState(null);
  const [error, setError] = useState(null);
  useEffect(() => { api.adminImportRequests().then(setList).catch(setError); }, []);

  const update = async (r, status, note) => {
    setError(null);
    try {
      const updated = await api.adminUpdateImport(r.id, status, note);
      setList((l) => l.map((x) => (x.id === r.id ? updated : x)));
    } catch (e) { setError(e); }
  };

  return (
    <>
      <ErrorBox error={error} />
      {list === null ? <p className="muted">{t("Loading…")}</p> : list.length === 0 ? <p className="muted">{t("No requests.")}</p> :
        list.map((r) => <ImportRow key={r.id} r={r} onUpdate={update} />)}
    </>
  );
}

function ImportRow({ r, onUpdate }) {
  const [status, setStatus] = useState(r.status);
  const [note, setNote] = useState(r.admin_note || "");
  return (
    <div className="card request">
      <div className="title-row">
        <strong>#{r.id} {r.medicine_name}</strong>
        <Status map={IMPORT_STATUS} value={r.status} />
      </div>
      <p className="muted small-text">
        {t("Customer #{id}", { id: r.user_id })}, {t("{n} pcs", { n: r.quantity })}{r.active_ingredient ? `, ${r.active_ingredient}` : ""}
        {r.country_of_origin ? t(", from {c}", { c: r.country_of_origin }) : ""}{r.city ? t(", to {c}", { c: r.city }) : ""}, {date(r.created_at)}
        {r.delivery_estimate && t(", expected {w}", { w: deliveryWindow(r.delivery_estimate) })}
      </p>
      {r.notes && <p className="note">{t("Customer:")} {r.notes}</p>}
      <div className="inline-form">
        <select value={status} onChange={(e) => setStatus(e.target.value)} aria-label={t("Status")}>
          {Object.keys(IMPORT_STATUS).map((s) => <option key={s} value={s}>{IMPORT_STATUS[s].label}</option>)}
        </select>
        <input value={note} onChange={(e) => setNote(e.target.value)} placeholder={t("Note to customer")} maxLength={2000} />
        <button className="btn small" onClick={() => onUpdate(r, status, note)}>{t("Save")}</button>
      </div>
    </div>
  );
}

// ---- products: list, add, edit, own photos ---------------------------------
const MAX_PHOTO_BYTES = 5 * 1024 * 1024; // same limit as the backend
const PHOTO_TYPES = ["image/jpeg", "image/png", "image/webp"];

// What the product screens call. The admin only sees products: each pharmacy changes its own (seller ops).
const ADMIN_PRODUCT_OPS = { list: api.adminProducts };
export const SELLER_PRODUCT_OPS = {
  list: api.sellerProducts, create: api.sellerCreateProduct, update: api.sellerUpdateProduct,
  uploadImage: api.sellerUploadProductImage, removeImage: api.sellerRemoveProductImage,
};

export function Products({ ops = ADMIN_PRODUCT_OPS, seller = false }) {
  const [products, setProducts] = useState(null);
  const [categories, setCategories] = useState([]);
  const [editing, setEditing] = useState(null); // null = closed, "new" = add form, or a product
  const [search, setSearch] = useState("");
  const [show, setShow] = useState("");
  const [pharmacy, setPharmacy] = useState(""); // admin: show one pharmacy
  const [pharmacies, setPharmacies] = useState([]); // admin: for each pharmacy's status
  const [newCat, setNewCat] = useState("");
  const [error, setError] = useState(null);
  const [notice, setNotice] = useState("");

  const load = () => {
    ops.list().then(setProducts).catch(setError);
    if (!seller) api.adminPharmacies().then(setPharmacies).catch(() => {});
    api.listCategories().then(setCategories).catch(setError);
  };
  useEffect(load, []);

  const catName = (id) => categories.find((c) => c.id === id)?.name || "";

  const run = async (fn, ok) => {
    setError(null); setNotice("");
    try { await fn(); setNotice(ok); load(); } catch (err) { setError(err); }
  };

  const saved = (message) => { setEditing(null); setError(null); setNotice(message); load(); };

  const q = search.trim().toLowerCase();
  const shown = (products || [])
    .filter((p) => !q || p.name.toLowerCase().includes(q) || p.active_ingredient.toLowerCase().includes(q))
    .filter((p) => !show || (show === "visible" ? p.is_active : show === "hidden" ? !p.is_active : p.stock_quantity === 0))
    .filter((p) => seller || !pharmacy || String(p.pharmacy_id ?? "none") === pharmacy);

  // Admin: the products grouped by pharmacy (counts are over all of that pharmacy's products).
  const groupOf = (list) => {
    const map = new Map();
    for (const p of list) {
      const key = String(p.pharmacy_id ?? "none");
      if (!map.has(key)) {
        const ph = pharmacies.find((x) => x.id === p.pharmacy_id);
        map.set(key, { key, name: p.pharmacy_name || t("No pharmacy"), status: ph?.status,
          place: p.pharmacy_city ? `${p.pharmacy_district} / ${p.pharmacy_city}` : "", items: [] });
      }
      map.get(key).items.push(p);
    }
    return [...map.values()].sort((a, b) => a.name.localeCompare(b.name, "tr"));
  };
  const groupsAll = seller ? [] : groupOf(products || []);
  const groups = seller ? [] : groupOf(shown).map((g) => {
    const all = groupsAll.find((x) => x.key === g.key).items;
    return { ...g, total: all.length, out: all.filter((p) => p.stock_quantity === 0).length, hidden: all.filter((p) => !p.is_active).length };
  });

  // One products table (the pharmacy column is not needed: each table is one pharmacy).
  const table = (list) => (
    <table className="table admin-products">
      <thead><tr><th>{t("Photo")}</th><th>{t("Name")}</th><th>{t("Category")}</th><th>{t("Price")}</th><th>{t("Stock")}</th><th>{t("Shop")}</th>{seller && <th></th>}</tr></thead>
      <tbody>
        {list.map((p) => (
          <tr key={p.id} className={p.is_active ? "" : "row-hidden"}>
            <td data-label={t("Photo")}><span className="thumb mini"><ProductImage product={p} categoryName={catName(p.category_id)} /></span></td>
            <td data-label={t("Name")}><strong>{p.name}</strong> {p.is_controlled && <Rx />}<div className="muted small-text">{p.active_ingredient}</div></td>
            <td data-label={t("Category")}>{catName(p.category_id) ? t(catName(p.category_id)) : "-"}</td>
            <td data-label={t("Price")}>{money(p.price)}</td>
            <td data-label={t("Stock")}>{p.stock_quantity === 0 ? <span className="status bad">{t("Out of stock")}</span> : p.stock_quantity}</td>
            <td data-label={t("Shop")}>{p.is_active ? <span className="status ok">{t("Visible")}</span> : <span className="status warn">{t("Hidden")}</span>}</td>
            {seller && <td><div className="actions">
              <button className="btn small" onClick={() => setEditing(p)}>{t("Edit")}</button>
              {p.is_active
                ? <button className="btn ghost small" onClick={() => run(() => ops.update(p.id, { is_active: false }), t("{name} is hidden from the shop.", { name: p.name }))}>{t("Hide")}</button>
                : <button className="btn ghost small" onClick={() => run(() => ops.update(p.id, { is_active: true }), t("{name} is back in the shop.", { name: p.name }))}>{t("Show")}</button>}
            </div></td>}
          </tr>
        ))}
      </tbody>
    </table>
  );

  return (
    <>
      {notice && <div className="alert ok">{notice}</div>}
      <ErrorBox error={error} />
      {!seller && <div className="alert info">{t("Each pharmacy manages its own products, prices and stock. You can see them here but not change them. To stop a pharmacy selling, suspend it on the Pharmacies page.")}</div>}
      <div className={seller ? "card table-card" : "card table-card toolbar-card"}>
        <div className="table-toolbar">
          <label className="table-search">
            <SearchIcon size={18} />
            <input type="search" value={search} onChange={(e) => setSearch(e.target.value)} placeholder={t("Search name or active ingredient")} aria-label={t("Search products")} />
          </label>
          {!seller && (
            <select value={pharmacy} onChange={(e) => setPharmacy(e.target.value)} aria-label={t("Pharmacy")}>
              <option value="">{t("All pharmacies")}</option>
              {groupsAll.map((g) => <option key={g.key} value={g.key}>{g.name}</option>)}
            </select>
          )}
          <select value={show} onChange={(e) => setShow(e.target.value)} aria-label={t("Show")}>
            <option value="">{t("All products")}</option>
            <option value="visible">{t("Visible in the shop")}</option>
            <option value="hidden">{t("Hidden")}</option>
            <option value="out">{t("Out of stock")}</option>
          </select>
          <span className="toolbar-push" />
          {seller && <button className="btn small" onClick={() => setEditing("new")}>+ {t("Add a product")}</button>}
        </div>
        {seller && (products === null ? <p className="muted table-empty">{t("Loading…")}</p> : shown.length === 0 ? <p className="muted table-empty">{t("No products found.")}</p> : table(shown))}
        {products && products.length > 0 && <p className="table-foot muted">{t("Showing {n} of {total} products", { n: shown.length, total: products.length })}</p>}
      </div>

      {/* Admin: one section per pharmacy, so you can see what each pharmacy sells. */}
      {!seller && (products === null ? <p className="muted">{t("Loading…")}</p> : groups.length === 0 ? (
        <div className="card"><p className="muted table-empty">{t("No products found.")}</p></div>
      ) : groups.map((g) => (
        <section key={g.key} className="card table-card pharmacy-products">
          <div className="table-card-head">
            <div>
              <h2>{g.name}</h2>
              <p className="muted small-text">
                {g.place && <>{g.place}, </>}
                {g.total === 1 ? t("1 product") : t("{n} products", { n: g.total })}
                {g.out > 0 && <>, {t("{n} out of stock", { n: g.out })}</>}
                {g.hidden > 0 && <>, {t("{n} hidden", { n: g.hidden })}</>}
              </p>
            </div>
            {g.status && <Status map={PHARMACY_STATUS} value={g.status} />}
          </div>
          {table(g.items)}
        </section>
      )))}

      {!seller && <form className="card narrow-card" onSubmit={(e) => { e.preventDefault(); run(async () => { await api.adminCreateCategory(newCat); setNewCat(""); }, t("Category added.")); }}>
        <h2>{t("Add a category")}</h2>
        <div className="inline-form">
          <input value={newCat} onChange={(e) => setNewCat(e.target.value)} required maxLength={100} placeholder={t("Category name")} aria-label={t("Category name")} />
          <button className="btn small">{t("Add category")}</button>
        </div>
        <p className="muted small-text">{t("Existing:")} {categories.map((c) => t(c.name)).join(", ") || t("none")}</p>
      </form>}

      {seller && editing && (
        <ProductEditor
          key={editing === "new" ? "new" : editing.id}
          product={editing === "new" ? null : editing}
          categories={categories}
          ops={ops}
          onClose={() => setEditing(null)}
          onSaved={saved}
        />
      )}
    </>
  );
}

const toForm = (p) => ({
  name: p?.name || "",
  active_ingredient: p?.active_ingredient || "",
  category_id: p?.category_id ? String(p.category_id) : "",
  price: p ? String(p.price) : "",
  stock_quantity: p ? String(p.stock_quantity) : "0",
  is_controlled: p?.is_controlled || false,
  is_active: p ? p.is_active : true,
  leaflet_text: p?.leaflet_text || "",
  leaflet_text_tr: p?.leaflet_text_tr || "",
  image_credit: p?.image_credit || "",
});

// One form for both "Add a product" and "Edit": all fields plus your own photo with a live preview.
function ProductEditor({ product, categories, ops, onClose, onSaved }) {
  const isNew = !product;
  const [form, setForm] = useState(() => toForm(product));
  const [file, setFile] = useState(null);        // the new photo chosen on this computer
  const [preview, setPreview] = useState(null);  // temporary address to show it before saving
  const [removePhoto, setRemovePhoto] = useState(false);
  const [dragging, setDragging] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState(null);
  const fileInput = useRef(null);

  // Close with the Escape key; free the preview when it is no longer needed.
  useEffect(() => {
    const onKey = (e) => e.key === "Escape" && !saving && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose, saving]);
  useEffect(() => () => preview && URL.revokeObjectURL(preview), [preview]);

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.type === "checkbox" ? e.target.checked : e.target.value });

  const pickFile = (f) => {
    setError(null);
    if (!f) return;
    if (!PHOTO_TYPES.includes(f.type)) return setError(t("Please choose a JPG, PNG or WebP photo."));
    if (f.size > MAX_PHOTO_BYTES) return setError(t("This photo is larger than 5 MB. Please choose a smaller one."));
    setFile(f);
    setPreview(URL.createObjectURL(f));
    setRemovePhoto(false);
    if (product && form.image_credit === (product.image_credit || "")) setForm((x) => ({ ...x, image_credit: "" }));
  };

  const cancelNewPhoto = () => {
    setFile(null); setPreview(null);
    if (fileInput.current) fileInput.current.value = "";
  };

  // What the shop will show after saving.
  const currentUrl = preview || (removePhoto ? null : product?.image_url);
  const previewProduct = { ...(product || {}), id: product?.id ?? "new", name: form.name || t("New product"),
    is_controlled: form.is_controlled, image_url: currentUrl };
  const catName = categories.find((c) => String(c.id) === form.category_id)?.name || "";

  const save = async (e) => {
    e.preventDefault();
    setError(null);
    setSaving(true);
    const fields = {
      name: form.name.trim(),
      active_ingredient: form.active_ingredient.trim(),
      category_id: form.category_id ? Number(form.category_id) : null,
      price: Number(form.price).toFixed(2),
      stock_quantity: Number(form.stock_quantity),
      is_controlled: form.is_controlled,
      leaflet_text: form.leaflet_text,
      leaflet_text_tr: form.leaflet_text_tr.trim() || null,
    };
    const credit = form.image_credit.trim();
    try {
      let p;
      if (isNew) {
        p = await ops.create({ ...fields, image_url: null, image_credit: null });
        if (!form.is_active) p = await ops.update(p.id, { is_active: false });
      } else {
        p = await ops.update(product.id, { ...fields, is_active: form.is_active });
      }
      if (file) {
        await ops.uploadImage(p.id, file, credit);
      } else if (removePhoto) {
        await ops.removeImage(p.id);
      } else if (!isNew && product.image_url && credit !== (product.image_credit || "")) {
        await ops.update(p.id, { image_credit: credit || null });
      }
      onSaved(isNew ? t("{name} was added.", { name: fields.name }) : t("{name} was saved.", { name: fields.name }));
    } catch (err) {
      setError(err);
      setSaving(false);
    }
  };

  return (
    <div className="modal-backdrop" onMouseDown={(e) => e.target === e.currentTarget && !saving && onClose()}>
      <form className="modal card" role="dialog" aria-modal="true" aria-labelledby="editor-title" onSubmit={save}>
        <div className="title-row">
          <h2 id="editor-title">{isNew ? t("Add a product") : t("Edit {name}", { name: product.name })}</h2>
          <button type="button" className="icon-close" onClick={onClose} aria-label={t("Close")} disabled={saving}>×</button>
        </div>

        <div className="editor-grid">
          <section className="photo-editor">
            <div className="photo-preview">
              <ProductImage product={previewProduct} categoryName={catName} />
              {file && <span className="photo-badge">{t("New photo, not saved yet")}</span>}
              {removePhoto && <span className="photo-badge warn">{t("Photo will be removed")}</span>}
            </div>
            <label
              className={`dropzone ${dragging ? "dragging" : ""}`}
              onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
              onDragLeave={() => setDragging(false)}
              onDrop={(e) => { e.preventDefault(); setDragging(false); pickFile(e.dataTransfer.files[0]); }}
            >
              <input ref={fileInput} type="file" accept="image/jpeg,image/png,image/webp" onChange={(e) => pickFile(e.target.files[0])} />
              <strong>{currentUrl ? t("Change photo") : t("Upload a photo")}</strong>
              <span className="muted small-text">{t("Click to choose, or drag a photo here. JPG, PNG or WebP, up to 5 MB.")}</span>
            </label>
            {file && <button type="button" className="btn ghost small" onClick={cancelNewPhoto}>{t("Cancel new photo")}</button>}
            {!file && currentUrl && <button type="button" className="btn ghost small" onClick={() => setRemovePhoto(true)}>{t("Remove photo")}</button>}
            {!file && removePhoto && <button type="button" className="btn ghost small" onClick={() => setRemovePhoto(false)}>{t("Undo, keep the photo")}</button>}
            {currentUrl && (
              <label>{t("Photo credit (optional)")}<input value={form.image_credit} onChange={set("image_credit")} maxLength={300} placeholder={t("e.g. Photo: E-Pharma team")} /></label>
            )}
          </section>

          <section>
            <label>{t("Name")}<input value={form.name} onChange={set("name")} required maxLength={200} /></label>
            <label>{t("Active ingredient")}<input value={form.active_ingredient} onChange={set("active_ingredient")} required maxLength={200} /></label>
            <label>{t("Category")}
              <select value={form.category_id} onChange={set("category_id")}>
                <option value="">{t("None")}</option>
                {categories.map((c) => <option key={c.id} value={c.id}>{t(c.name)}</option>)}
              </select>
            </label>
            <div className="row-2">
              <label>{t("Price (TL)")}<input type="number" step="0.01" min="0" value={form.price} onChange={set("price")} required /></label>
              <label>{t("Stock")}<input type="number" min="0" step="1" value={form.stock_quantity} onChange={set("stock_quantity")} required /></label>
            </div>
            <label className="check"><input type="checkbox" checked={form.is_controlled} onChange={set("is_controlled")} /> {t("Needs a prescription (controlled)")}</label>
            <label className="check"><input type="checkbox" checked={form.is_active} onChange={set("is_active")} /> {t("Visible in the shop")}</label>
            <label>{t("Leaflet text (the AI assistant answers from this)")}<textarea rows="5" value={form.leaflet_text} onChange={set("leaflet_text")} /></label>
            <label>{t("Leaflet text in Turkish (optional, shown when the site is in TR)")}<textarea rows="4" value={form.leaflet_text_tr} onChange={set("leaflet_text_tr")} lang="tr" /></label>
          </section>
        </div>

        <ErrorBox error={error} />
        <div className="actions modal-actions">
          <button type="button" className="btn ghost" onClick={onClose} disabled={saving}>{t("Cancel")}</button>
          <button className="btn" disabled={saving}>{saving ? t("Saving…") : isNew ? t("Add product") : t("Save changes")}</button>
        </div>
      </form>
    </div>
  );
}

const ORDER_FILTERS = [
  ["", "All"], ["PAID", "Paid by card"], ["CONFIRMED_COD", "Cash on delivery"], ["SHIPPED", "On the way"],
  ["DELIVERED", "Delivered"], ["PENDING_REVIEW", "Waiting for pharmacist"],
];

const ADMIN_ORDER_OPS = { list: (status, pharmacy) => api.adminOrdersOf({ status, pharmacy_id: pharmacy }), ship: api.adminShipOrder, deliver: api.adminDeliverOrder };
// Pharmacies only see their orders: E-Pharma collects the products and ships them (like Trendyol).
export const SELLER_ORDER_OPS = { list: (status) => api.sellerOrders(status) };

export function Orders({ ops = ADMIN_ORDER_OPS, seller = false }) {
  const [filter, setFilter] = useState("");
  const [search, setSearch] = useState("");
  const [pharmacy, setPharmacy] = useState("");
  const [pharmacies, setPharmacies] = useState([]);
  const [orders, setOrders] = useState(null);
  const [error, setError] = useState(null);
  const [notice, setNotice] = useState("");

  useEffect(() => {
    setOrders(null);
    ops.list(filter, pharmacy).then(setOrders).catch(setError);
  }, [filter, pharmacy]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { if (!seller) api.adminPharmacies().then(setPharmacies).catch(() => {}); }, [seller]);

  const act = async (fn, o, text) => {
    setError(null); setNotice("");
    try {
      const updated = await fn(o.id);
      setOrders((l) => (filter && updated.status !== filter ? l.filter((x) => x.id !== o.id) : l.map((x) => (x.id === o.id ? updated : x))));
      setNotice(t(text, { id: o.id }));
    } catch (e) { setError(e); }
  };

  const q = search.trim().toLowerCase();
  const shown = (orders || []).filter((o) => !q || [`#${o.id}`, String(o.id), o.shipping_name, o.shipping_city, o.shipping_district, o.pharmacy_name]
    .some((v) => v && String(v).toLowerCase().includes(q)));

  return (
    <>
      {notice && <div className="alert ok">{notice}</div>}
      <ErrorBox error={error} />
      <div className="card table-card">
        <div className="table-toolbar">
          <label className="table-search">
            <SearchIcon size={18} />
            <input type="search" value={search} onChange={(e) => setSearch(e.target.value)}
              placeholder={seller ? t("Search order, customer or city") : t("Search order, customer, city or pharmacy")} aria-label={t("Search orders")} />
          </label>
          <select value={filter} onChange={(e) => setFilter(e.target.value)} aria-label={t("Status")}>
            {ORDER_FILTERS.map(([v, l]) => <option key={v} value={v}>{v ? t(l) : t("All statuses")}</option>)}
          </select>
          {!seller && (
            <select value={pharmacy} onChange={(e) => setPharmacy(e.target.value)} aria-label={t("Pharmacy")}>
              <option value="">{t("All pharmacies")}</option>
              {pharmacies.filter((p) => p.status !== "PENDING").map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
            </select>
          )}
        </div>
        {orders === null ? <p className="muted table-empty">{t("Loading…")}</p> : shown.length === 0 ? <p className="muted table-empty">{t("No orders.")}</p> : (
          <table className="table">
            <thead><tr><th>{t("Order")}</th>{!seller && <th>{t("Pharmacy")}</th>}<th>{t("Deliver to")}</th><th>{t("Total")}</th>{<th>{seller ? t("You receive") : t("Commission")}</th>}<th>{t("Payment")}</th><th>{t("Status")}</th><th>{t("Expected")}</th>{ops.ship && <th></th>}</tr></thead>
            <tbody>
              {shown.map((o) => (
                <tr key={o.id}>
                  <td data-label={t("Order")}>#{o.id} <span className="muted small-text">{o.shipping_name || t("Customer #{id}", { id: o.user_id })}</span></td>
                  {!seller && <td data-label={t("Pharmacy")}>{o.pharmacy_name || "-"}</td>}
                  <td data-label={t("Deliver to")}>{o.shipping_city ? `${o.shipping_district} / ${o.shipping_city}` : "-"}</td>
                  <td data-label={t("Total")}>{money(seller ? o.subtotal ?? o.total : o.total)}</td>
                  <td data-label={seller ? t("You receive") : t("Commission")}>{o.commission_amount == null ? "-" : seller ? money(o.pharmacy_earning) : money(o.commission_amount)}</td>
                  <td data-label={t("Payment")}>{o.payment_method ? PAYMENT_LABEL[o.payment_method] : "-"}{o.payment_method === "CASH_ON_DELIVERY" && !o.is_paid && <span className="muted small-text"> {t("(collect)")}</span>}</td>
                  <td data-label={t("Status")}><Status map={ORDER_STATUS} value={o.status} /></td>
                  <td data-label={t("Expected")}>{o.status === "DELIVERED" ? t("Done") : deliveryWindow(o.delivery_estimate)}</td>
                  {ops.ship && <td><div className="actions">
                    {["PAID", "CONFIRMED_COD"].includes(o.status) && (
                      <button className="btn small" onClick={() => act(ops.ship, o, "Order #{id} is on the way.")}>{t("Ship")}</button>
                    )}
                    {o.status === "SHIPPED" && (
                      <button className="btn small" onClick={() => act(ops.deliver, o, "Order #{id} is delivered.")}>{t("Mark delivered")}</button>
                    )}
                  </div></td>}
                </tr>
              ))}
            </tbody>
          </table>
        )}
        {orders && orders.length > 0 && <p className="table-foot muted">{t("Showing {n} of {total} orders", { n: shown.length, total: orders.length })}</p>}
      </div>
    </>
  );
}

const ROLES = [["customer", "Customer"], ["pharmacist", "Pharmacist"], ["admin", "Admin"]];
const ROLE_NAME = Object.fromEntries(ROLES);

// All accounts. Only an admin can give the pharmacist or admin role (public sign-up always makes customers).
export function Users() {
  const { user: me } = useAuth();
  const empty = { full_name: "", email: "", password: "", role: "pharmacist" };
  const [form, setForm] = useState(empty);
  const [users, setUsers] = useState(null);
  const [filter, setFilter] = useState({ role: "", q: "" });
  const [error, setError] = useState(null);
  const [msg, setMsg] = useState(null);
  const [busy, setBusy] = useState(false);
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const load = () => api.adminUsers(filter).then(setUsers).catch(setError);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { const timer = setTimeout(load, 250); return () => clearTimeout(timer); }, [filter.role, filter.q]);

  const create = async (e) => {
    e.preventDefault();
    setError(null); setMsg(null);
    if (form.role === "admin" && !window.confirm(t("Give {name} full admin rights?", { name: form.full_name }))) return;
    setBusy(true);
    try {
      const u = await api.adminCreateUser(form);
      setMsg(t("{role} account created for {name}. They can log in with {email} and the password you chose.", { role: t(ROLE_NAME[u.role]), name: u.full_name, email: u.email }));
      setForm(empty);
      load();
    } catch (err) { setError(err); } finally { setBusy(false); }
  };

  const update = async (u, change, question) => {
    setError(null); setMsg(null);
    if (question && !window.confirm(question)) return;
    try {
      const updated = await api.adminUpdateUser(u.id, change);
      setUsers((l) => l.map((x) => (x.id === u.id ? updated : x)));
      setMsg(change.role
        ? t(`{name} is now ${updated.role === "admin" ? "an admin" : `a ${updated.role}`}.`, { name: updated.full_name })
        : t(updated.is_active ? "{name}'s account is now active." : "{name}'s account is now turned off.", { name: updated.full_name }));
    } catch (err) { setError(err); }
  };

  const changeRole = (u, role) => update(u, { role },
    role === "admin" ? t("Give {name} full admin rights?", { name: u.full_name }) : t("Change {name} from {from} to {to}?", { name: u.full_name, from: t(ROLE_NAME[u.role]), to: t(ROLE_NAME[role]) }));

  const counts = users ? Object.fromEntries(ROLES.map(([r]) => [r, users.filter((u) => u.role === r).length])) : {};

  return (
    <div className="users-tab">
      <div className="alert info">
        {t("Anyone can sign up, but always as a customer. Only an admin can make someone a pharmacist or admin, here. You can't change your own role, and there is always at least one admin.")}
      </div>
      <div className="two-col users-cols">
        <form className="card" onSubmit={create}>
          <h2>{t("Create a staff account")}</h2>
          <label>{t("Role")}
            <select value={form.role} onChange={set("role")}>
              {ROLES.map(([v, l]) => <option key={v} value={v}>{t(l)}</option>)}
            </select>
          </label>
          <label>{t("Full name")}<input value={form.full_name} onChange={set("full_name")} required minLength={2} maxLength={120} /></label>
          <label>{t("E-mail")}<input type="email" value={form.email} onChange={set("email")} required /></label>
          <label>{t("Temporary password")} <span className="muted">{t("(at least 8 characters)")}</span>
            <PasswordInput value={form.password} onChange={set("password")} required minLength={8} maxLength={72} autoComplete="new-password" />
          </label>
          <p className="muted small-text">{t("Give them the password privately. They can change it on their My account page.")}</p>
          <button className="btn wide" disabled={busy}>{t(`Create ${form.role} account`)}</button>
        </form>

        <section className="card">
          <div className="title-row">
            <h2>{t("All accounts")} {users && <span className="muted small-text">({users.length})</span>}</h2>
          </div>
          <div className="users-tools">
            <input type="search" placeholder={t("Search name or e-mail")} value={filter.q}
              onChange={(e) => setFilter({ ...filter, q: e.target.value })} aria-label={t("Search users")} />
            <select value={filter.role} onChange={(e) => setFilter({ ...filter, role: e.target.value })} aria-label={t("Role")}>
              <option value="">{t("All roles")}</option>
              {ROLES.map(([v, l]) => <option key={v} value={v}>{t(l + "s")}</option>)}
            </select>
          </div>
          {msg && <div className="alert ok">{msg}</div>}
          <ErrorBox error={error} />
          {users === null ? <p className="muted">{t("Loading…")}</p> : users.length === 0 ? <p className="muted">{t("No accounts found.")}</p> : (
            <table className="table users-table">
              <thead><tr><th>{t("Name")}</th><th>{t("Role")}</th><th>{t("Status")}</th><th></th></tr></thead>
              <tbody>
                {users.map((u) => {
                  const self = me && u.id === me.id;
                  return (
                    <tr key={u.id} className={u.is_active ? "" : "inactive"}>
                      <td data-label={t("Name")}>
                        <strong>{u.full_name}</strong>{self && <span className="status ok you">{t("You")}</span>}
                        <div className="muted small-text">{u.email}</div>
                      </td>
                      <td data-label={t("Role")}>
                        <select value={u.role} disabled={self} onChange={(e) => changeRole(u, e.target.value)}
                          aria-label={t("Role of {name}", { name: u.full_name })} title={self ? t("You can't change your own role") : t("Change role")}>
                          {ROLES.map(([v, l]) => <option key={v} value={v}>{t(l)}</option>)}
                        </select>
                      </td>
                      <td data-label={t("Status")}>
                        {u.is_active ? <span className="status ok">{t("Active")}</span> : <span className="status bad">{t("Turned off")}</span>}
                      </td>
                      <td>
                        {!self && (u.is_active ? (
                          <button className="btn ghost small" onClick={() => update(u, { is_active: false },
                            t("Turn off {name}'s account? They won't be able to log in.", { name: u.full_name }))}>{t("Turn off")}</button>
                        ) : (
                          <button className="btn ghost small" onClick={() => update(u, { is_active: true })}>{t("Turn on")}</button>
                        ))}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          )}
          {users && !filter.role && !filter.q && (
            <p className="muted small-text">
              {ROLES.map(([r]) => t(counts[r] === 1 ? `1 ${r}` : `{n} ${r}s`, { n: counts[r] })).join(", ")}
            </p>
          )}
        </section>
      </div>
    </div>
  );
}

export function Audit() {
  const [logs, setLogs] = useState(null);
  const [error, setError] = useState(null);
  const [names, setNames] = useState({});
  const [search, setSearch] = useState("");
  useEffect(() => {
    api.adminAuditLogs(200).then(setLogs).catch(setError);
    // show who did it by name, not only by number
    api.adminUsers().then((us) => setNames(Object.fromEntries(us.map((u) => [u.id, u.full_name])))).catch(() => {});
  }, []);
  const q = search.trim().toLowerCase();
  const shown = (logs || []).filter((l) => !q || [l.action, l.entity, l.detail, names[l.actor_id], l.entity_id != null && `#${l.entity_id}`]
    .some((v) => v && String(v).toLowerCase().includes(q)));
  return (
    <div className="card table-card">
      <div className="table-toolbar">
        <label className="table-search">
          <SearchIcon size={18} />
          <input type="search" value={search} onChange={(e) => setSearch(e.target.value)} placeholder={t("Search action, user or detail")} aria-label={t("Search the audit log")} />
        </label>
      </div>
      <ErrorBox error={error} />
      {logs === null ? <p className="muted table-empty">{t("Loading…")}</p> : shown.length === 0 ? <p className="muted table-empty">{t("Nothing found.")}</p> : (
        <table className="table">
          <thead><tr><th>{t("When")}</th><th>{t("User")}</th><th>{t("Action")}</th><th>{t("What")}</th><th>{t("Detail")}</th></tr></thead>
          <tbody>
            {shown.map((l) => (
              <tr key={l.id}>
                <td data-label={t("When")}>{date(l.created_at)}</td>
                <td data-label={t("User")}>{l.actor_id == null ? "-" : names[l.actor_id] || `#${l.actor_id}`}</td>
                <td data-label={t("Action")}><code>{l.action}</code></td>
                <td data-label={t("What")}>{l.entity} {l.entity_id != null && `#${l.entity_id}`}</td>
                <td data-label={t("Detail")}>{l.detail || ""}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
