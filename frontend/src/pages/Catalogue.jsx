import { useEffect, useMemo, useState } from "react";
import { Link, Navigate, useLocation, useSearchParams } from "react-router-dom";
import { listCatalogue } from "../api";
import { useAuth } from "../AuthContext";
import { ErrorBox } from "../components/ui";
import ProductCard from "../components/ProductCard";
import { money } from "../format";
import useCategories from "../useCategories";
import { t } from "../i18n";

const SORTS = {
  name: ["Name A-Z", (a, b) => a.name.localeCompare(b.name)],
  price_asc: ["Price: low to high", (a, b) => a.price - b.price],
  price_desc: ["Price: high to low", (a, b) => b.price - a.price],
};

// Dosage form, read from the product name ("... 500 mg Capsules").
const FORMS = ["Tablets", "Capsules", "Syrups and drops", "Creams and ointments", "Nasal sprays", "Lozenges"];
export function formOf(name = "") {
  const n = name.toLowerCase();
  if (/syrup|drops|oral solution|suspension/.test(n)) return "Syrups and drops";
  if (/spray/.test(n)) return "Nasal sprays";
  if (/cream|gel|ointment/.test(n)) return "Creams and ointments";
  if (/lozenge/.test(n)) return "Lozenges";
  if (/capsule|caps\b/.test(n)) return "Capsules";
  return "Tablets";
}

// How many medicines the home page shows before "View all medicines".
const FEATURED_COUNT = 14; // CSS shows 8 to 12 of them, one or two full rows for the screen width

// Two pages share this file:
//   "/"           home: hero, categories and a few featured medicines
//   "/medicines"  all medicines, with search, category, prescription filter and sort
export default function Catalogue({ all = false }) {
  const [params, setParams] = useSearchParams();
  const location = useLocation();
  const q = params.get("q") || "";
  const categoryId = params.get("category") || "";
  const rx = params.get("rx") || "";
  const forms = (params.get("form") || "").split(",").filter((f) => FORMS.includes(f));
  const maxPrice = Number(params.get("max")) || 0;
  const inStock = params.get("stock") === "1";
  const [filtersOpen, setFiltersOpen] = useState(false);
  const [sort, setSort] = useState("name");
  const [products, setProducts] = useState(null);
  const [error, setError] = useState(null);
  const { categories, nameOf } = useCategories();
  const { user } = useAuth();
  const filtered = Boolean(q || categoryId || rx || forms.length || maxPrice || inStock);

  useEffect(() => {
    if (!all && filtered) return; // old links like "/?category=3" are sent to /medicines below
    setError(null);
    setProducts(null);
    listCatalogue({ q: q.trim(), category_id: categoryId, controlled: rx })
      .then(setProducts)
      .catch((e) => { setError(e); setProducts([]); });
  }, [q, categoryId, rx, all, filtered]);

  // "Shop Now" (#products) scrolls down to the medicines once they are on the page.
  useEffect(() => {
    if (location.hash === "#products" && products) {
      document.getElementById("products")?.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }, [location.hash, location.search, products]);

  // Sold-out products always at the end. The home page shows only a few in-stock ones.
  const sorted = useMemo(() => {
    if (!products) return null;
    const list = [...products].sort((a, b) => (a.stock_quantity <= 0) - (b.stock_quantity <= 0) || SORTS[sort][1](a, b));
    if (!all) return list.filter((p) => p.stock_quantity > 0).slice(0, FEATURED_COUNT);
    // Form, price and stock are filtered here in the browser; search, category and Rx by the server.
    return list.filter((p) => (!forms.length || forms.includes(formOf(p.name)))
      && (!maxPrice || Number(p.price) <= maxPrice) && (!inStock || p.stock_quantity > 0));
  }, [products, sort, all, forms.join(), maxPrice, inStock]); // eslint-disable-line react-hooks/exhaustive-deps

  // Only offer the forms we sell, and a price slider from the cheapest to the dearest medicine.
  const formsHere = useMemo(() => FORMS.filter((f) => (products || []).some((p) => formOf(p.name) === f)), [products]);
  const priceTop = useMemo(() => Math.ceil(Math.max(0, ...(products || []).map((p) => Number(p.price))) / 5) * 5, [products]);
  const priceLow = useMemo(() => Math.floor(Math.min(priceTop, ...(products || []).map((p) => Number(p.price))) / 5) * 5, [products, priceTop]);
  const toggleForm = (f) => setParam("form", (forms.includes(f) ? forms.filter((x) => x !== f) : [...forms, f]).join(","));
  const setRx = (want, on) => {
    // two boxes: "Prescription only" (true) and "No prescription needed" (false); both or none = any
    const now = { true: rx === "true", false: rx === "false" };
    now[want] = on;
    setParam("rx", now.true === now.false ? "" : now.true ? "true" : "false");
  };
  const activeCount = (categoryId ? 1 : 0) + (rx ? 1 : 0) + forms.length + (maxPrice ? 1 : 0) + (inStock ? 1 : 0);

  const setParam = (k, v) => {
    const next = new URLSearchParams(params);
    v ? next.set(k, v) : next.delete(k);
    setParams(next);
  };

  // Old links ("/?category=3", "/?q=...") now live on the medicines page.
  if (!all && filtered) return <Navigate to={`/medicines${location.search}`} replace />;

  const catName = categoryId ? nameOf(Number(categoryId)) : "";
  const title = !all ? t("Featured medicines")
    : q ? t("Results for “{q}”", { q }) : categoryId ? (catName ? t(catName) : t("Medicines")) : t("All medicines");

  return (
    <>
      {!all && (
        <>
          <section className="hero hero-photo">
            <div className="hero-text">
              <h1>{t("Welcome to the E-Pharma Marketplace").split("E-Pharma").flatMap((part, i) => i ? [<span key={i} className="nowrap">E-Pharma</span>, part] : [part])}</h1>
              <p>{t("Buy your medicines from licensed pharmacies across Türkiye. Compare prices and order from the one nearest you.")}</p>
              <div className="hero-cta">
                <Link to="/medicines" className="btn big">{t("Browse medicines")}</Link>
                <Link to="/pharmacies" className="btn outline big">{t("Find a pharmacy near you")}</Link>
              </div>
            </div>
            <div className="hero-media">
              <img src="/images/pharmacist-consultation.jpg" width="1280" height="999"
                alt={t("A pharmacist explains a prescription to a customer")} />
            </div>
          </section>
        </>
      )}

      <section id="products" className={all ? "block products-block shop-layout" : "block products-block"}>
        {all && (
          <aside className={filtersOpen ? "shop-side open" : "shop-side"} aria-label={t("Filter medicines")}>
            <button type="button" className="filters-toggle" aria-expanded={filtersOpen} onClick={() => setFiltersOpen((o) => !o)}>
              <span>{t("Filters")}{activeCount > 0 && <span className="filter-count">{activeCount}</span>}</span>
              <span aria-hidden="true">{filtersOpen ? "−" : "+"}</span>
            </button>
            <div className="filter-body">
              <h2 className="filter-heading">{t("Filter medicines")}</h2>

              <h3 className="side-title">{t("Category")}</h3>
              <nav className="side-list">
                <button className={!categoryId ? "active" : undefined} aria-current={!categoryId ? "true" : undefined}
                  onClick={() => setParam("category", "")}>{t("All medicines")}</button>
                {categories.map((c) => (
                  <button key={c.id} className={categoryId === String(c.id) ? "active" : undefined}
                    aria-current={categoryId === String(c.id) ? "true" : undefined}
                    onClick={() => setParam("category", String(c.id))}>{t(c.name)}</button>
                ))}
              </nav>

              <fieldset className="filter-group">
                <legend className="side-title">{t("Prescription type")}</legend>
                <label className="check-row"><input type="checkbox" checked={rx === "true"} onChange={(e) => setRx("true", e.target.checked)} /> {t("Prescription only (Rx)")}</label>
                <label className="check-row"><input type="checkbox" checked={rx === "false"} onChange={(e) => setRx("false", e.target.checked)} /> {t("No prescription needed")}</label>
              </fieldset>

              {formsHere.length > 1 && (
                <fieldset className="filter-group">
                  <legend className="side-title">{t("Dosage form")}</legend>
                  {formsHere.map((f) => (
                    <label key={f} className="check-row"><input type="checkbox" checked={forms.includes(f)} onChange={() => toggleForm(f)} /> {t(f)}</label>
                  ))}
                </fieldset>
              )}

              {priceTop > priceLow && (
                <div className="filter-group">
                  <label className="side-title" htmlFor="price-max">{t("Price")}</label>
                  <input id="price-max" className="price-range" type="range" min={priceLow} max={priceTop} step="5"
                    value={maxPrice || priceTop} onChange={(e) => setParam("max", Number(e.target.value) >= priceTop ? "" : e.target.value)} />
                  <div className="range-labels"><span>{money(priceLow)}</span><strong>{t("Up to {price}", { price: money(maxPrice || priceTop) })}</strong></div>
                </div>
              )}

              <fieldset className="filter-group">
                <legend className="side-title">{t("Availability")}</legend>
                <label className="check-row"><input type="checkbox" checked={inStock} onChange={(e) => setParam("stock", e.target.checked ? "1" : "")} /> {t("In stock only")}</label>
              </fieldset>

              {filtered && <button className="btn outline small wide clear-filters" onClick={() => setParams({})}>{t("Clear filters")}</button>}
            </div>
          </aside>
        )}
        <div className="shop-main">
        <div className="shop-head">
          <div>
            {all && <nav className="breadcrumb" aria-label={t("Breadcrumb")}><Link to="/">{t("Home")}</Link><span>/</span><span aria-current="page">{t("Medicines")}</span></nav>}
            {all ? <h1 className="section-title page-title">{title}</h1> : <h2 className="section-title">{title}</h2>}
            {sorted && all && <span className="muted">{sorted.length === 1 ? t("1 product") : t("{n} products", { n: sorted.length })}</span>}
          </div>
          {!all ? (
            null
          ) : (
          <div className="shop-tools">
            <select value={sort} onChange={(e) => setSort(e.target.value)} aria-label={t("Sort")}>
              {Object.entries(SORTS).map(([k, [l]]) => <option key={k} value={k}>{t(l)}</option>)}
            </select>
          </div>
          )}
        </div>
        <ErrorBox error={error} />
        {sorted === null ? (
          <div className="grid">{[0, 1, 2, 3].map((i) => <div key={i} className="product-card skeleton" />)}</div>
        ) : sorted.length === 0 ? (
          <div className="empty">
            <p>{t("No medicines match your search.")}</p>
            {user?.role === "customer" && <p>{t("Can't find it?")} <Link to="/requests">{t("Request a rare or foreign medicine")}</Link>.</p>}
          </div>
        ) : (
          <div className={all ? "grid" : "grid featured-grid"}>
            {sorted.map((p) => <ProductCard key={p.id} product={p} categoryName={nameOf(p.category_id)} />)}
          </div>
        )}
        {!all && products && products.length > (sorted?.length || 0) && (
          <div className="center view-all-row">
            <Link to="/medicines" className="btn big">{t("See all {n} medicines", { n: products.length })}</Link>
          </div>
        )}
        </div>
      </section>

    </>
  );
}
