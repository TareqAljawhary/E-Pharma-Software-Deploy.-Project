import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { checkoutSplit, deliveryEstimate } from "../api";
import { useAuth } from "../AuthContext";
import { useCart } from "../CartContext";
import { ErrorBox } from "../components/ui";
import ProductImage from "../components/ProductImage";
import { LockIcon } from "../components/Icons";
import useCategories from "../useCategories";
import CitySelect from "../components/CitySelect";
import DeliveryEstimate from "../components/DeliveryEstimate";
import { money } from "../format";
import useDeliveryFee from "../useDeliveryFee";
import { t } from "../i18n";

const ADDRESS_KEY = "epharma_address";
const EMPTY_ADDRESS = { full_name: "", phone: "", city: "", district: "", address: "" };

function loadAddress() {
  try {
    return { ...EMPTY_ADDRESS, ...JSON.parse(localStorage.getItem(ADDRESS_KEY)) };
  } catch {
    return EMPTY_ADDRESS;
  }
}

export default function Cart() {
  const delivery = useDeliveryFee();
  const { items, setQuantity, remove, clear, total, needsPrescription } = useCart();
  const { user } = useAuth();
  const navigate = useNavigate();
  const [address, setAddress] = useState(loadAddress);
  const [estimate, setEstimate] = useState(null);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const { nameOf } = useCategories();
  const set = (k) => (e) => setAddress({ ...address, [k]: e.target.value });

  // Fill the name from the account the first time.
  useEffect(() => {
    if (user && !address.full_name) setAddress((a) => ({ ...a, full_name: user.full_name }));
  }, [user]); // eslint-disable-line react-hooks/exhaustive-deps

  // Live delivery estimate when the city changes.
  useEffect(() => {
    if (!address.city) return setEstimate(null);
    deliveryEstimate(address.city, needsPrescription ? "prescription" : "normal")
      .then(setEstimate)
      .catch(() => setEstimate(null));
  }, [address.city, needsPrescription]);

  const placeOrder = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      // One order per pharmacy: each pharmacy checks, packs and ships its own part.
      const orders = await checkoutSplit(
        items.map((i) => ({ product_id: i.product.id, quantity: i.quantity })),
        address
      );
      try { localStorage.setItem(ADDRESS_KEY, JSON.stringify(address)); } catch { /* ignore */ }
      clear();
      if (orders.length === 1) navigate(`/orders/${orders[0].id}`);
      else navigate("/orders", { state: { split: orders.length } });
    } catch (err) {
      setError(err);
    } finally {
      setBusy(false);
    }
  };

  if (items.length === 0) {
    return (
      <div className="empty big-empty">
        <h1>{t("Your cart is empty")}</h1>
        <p>{t("Find what you need in our pharmacy.")}</p>
        <Link to="/" className="btn">{t("Browse medicines")}</Link>
      </div>
    );
  }

  const canOrder = user && user.role === "customer";
  // E-Pharma ships the whole cart: one delivery fee, free from the free-delivery amount (the backend decides the same way).
  const fee = total >= delivery.free_over ? 0 : delivery.fee;
  // Group the cart by pharmacy, like the orders it will become.
  const groups = [];
  items.forEach((i) => {
    const key = String(i.product.pharmacy_id ?? "none");
    let g = groups.find((x) => x.key === key);
    if (!g) groups.push(g = { key, id: i.product.pharmacy_id, name: i.product.pharmacy_name, items: [], total: 0 });
    g.items.push(i);
    g.total += Number(i.product.price) * i.quantity;
  });

  return (
    <>
      <h1 className="page-title">{t("Shopping cart")} <span className="muted">({items.length === 1 ? t("1 item") : t("{n} items", { n: items.length })})</span></h1>
      <div className="checkout-layout">
        <div>
          {groups.length > 1 && (
            <p className="alert info">{t("Your cart has products from {n} pharmacies. It becomes {n} orders, one per pharmacy. E-Pharma collects them and delivers them to you.", { n: groups.length })}</p>
          )}
          {groups.map((g) => (
          <div key={g.key} className="card cart-items">
            {g.name && (
              <div className="cart-store">
                <span>{t("From")} {g.id ? <Link to={`/pharmacies/${g.id}`}><strong>{g.name}</strong></Link> : <strong>{g.name}</strong>}</span>
                {groups.length > 1 && <span className="muted small-text">{money(g.total)}</span>}
              </div>
            )}
            {g.items.map(({ product: p, quantity }) => (
              <div key={p.id} className="cart-item">
                <Link to={`/products/${p.id}`} className="thumb"><ProductImage product={p} categoryName={nameOf(p.category_id)} /></Link>
                <div className="cart-item-info">
                  <Link to={`/products/${p.id}`} className="cart-item-name">{p.name}</Link>
                  <span className="muted small-text">{t(p.active_ingredient)}, {t("{price} each", { price: money(p.price) })}</span>
                  {p.is_controlled && <span className="rx-note">{t("Prescription needed")}</span>}
                </div>
                <div className="stepper small" role="group" aria-label={t("Quantity of {name}", { name: p.name })}>
                  <button onClick={() => setQuantity(p.id, quantity - 1)} aria-label={t("Less")}>−</button>
                  <input type="number" min="1" max="100" value={quantity}
                    onChange={(e) => setQuantity(p.id, Number(e.target.value) || 1)} aria-label={t("Quantity of {name}", { name: p.name })} />
                  <button onClick={() => setQuantity(p.id, quantity + 1)} aria-label={t("More")}>+</button>
                </div>
                <strong className="cart-item-total">{money(Number(p.price) * quantity)}</strong>
                <button className="icon-btn remove" onClick={() => remove(p.id)} aria-label={t("Remove {name}", { name: p.name })} title={t("Remove")}>✕</button>
              </div>
            ))}
          </div>
          ))}

          {needsPrescription && (
            <div className="alert warn">
              {t("Your cart has a prescription medicine. After you place the order, upload your prescription (PDF or PNG, up to 5 MB). Payment unlocks when a pharmacist approves it.")}
            </div>
          )}

          {canOrder && (
            <form id="checkout-form" className="card" onSubmit={placeOrder}>
              <h2>{t("Delivery address")}</h2>
              <p className="muted small-text">{t("We deliver to all 81 provinces of Türkiye. You choose how to pay on the next page.")}</p>
              <div className="row-2">
                <label>{t("Full name")}<input value={address.full_name} onChange={set("full_name")} required minLength={2} autoComplete="name" /></label>
                <label>{t("Phone")}<input value={address.phone} onChange={set("phone")} required placeholder="0532 123 45 67" inputMode="tel" autoComplete="tel" /></label>
              </div>
              <div className="row-2">
                <label>{t("City (il)")}<CitySelect value={address.city} onChange={(city) => setAddress({ ...address, city })} required /></label>
                <label>{t("District (ilçe)")}<input value={address.district} onChange={set("district")} required minLength={2} placeholder={t("e.g. Kadıköy")} /></label>
              </div>
              <label>{t("Address")}<textarea rows="2" value={address.address} onChange={set("address")} required minLength={5} maxLength={300}
                placeholder={t("Neighbourhood, street, building no, flat no")} autoComplete="street-address" /></label>
            </form>
          )}
        </div>

        <aside className="card summary">
          <h2>{t("Order summary")}</h2>
          <div className="summary-row"><span>{t("Subtotal")}</span><span>{money(total)}</span></div>
          <div className="summary-row"><span>{t("Delivery")}</span>{fee === 0 ? <span className="free">{t("Free")}</span> : <span>{money(fee)}</span>}</div>
          {fee > 0 && <p className="muted small-text free-hint">{t("Add {amount} more for free delivery.", { amount: money(delivery.free_over - total) })}</p>}
          <div className="summary-row total"><span>{t("Total")}</span><span>{money(total + fee)}</span></div>
          <DeliveryEstimate estimate={estimate} label={needsPrescription ? t("If approved and paid today") : t("Expected delivery")} />
          <ErrorBox error={error} />
          {!user ? (
            <Link to="/login" className="btn big wide">{t("Log in to order")}</Link>
          ) : !canOrder ? (
            <p className="muted">{t("Only customer accounts can place orders.")}</p>
          ) : (
            <button form="checkout-form" className="btn big wide" disabled={busy}>{busy ? t("Placing order…") : groups.length > 1 ? t("Place {n} orders", { n: groups.length }) : t("Place order")}</button>
          )}
          <p className="muted small-text secure"><LockIcon size={14} /> {t("Secure checkout. Pay by card or cash on delivery.")}</p>
        </aside>
      </div>
    </>
  );
}
