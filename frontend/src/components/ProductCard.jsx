import { Link } from "react-router-dom";
import { useCart } from "../CartContext";
import { useAuth } from "../AuthContext";
import ProductImage from "./ProductImage";
import { money } from "../format";
import { t } from "../i18n";

export function StockNote({ stock }) {
  if (stock <= 0) return <span className="stock out">{t("Out of stock")}</span>;
  if (stock <= 5) return <span className="stock low">{t("Only {n} left", { n: stock })}</span>;
  return <span className="stock ok">{t("In stock")}</span>;
}

export default function ProductCard({ product: p, categoryName, fromStore = false }) {
  const href = `/products/${p.id}${fromStore ? "?store=1" : ""}`;
  const { add } = useCart();
  const { user } = useAuth();
  const canBuy = !user || user.role === "customer";

  return (
    <article className="product-card">
      <Link to={href} className="product-media" tabIndex={-1} aria-hidden="true">
        <ProductImage product={p} categoryName={categoryName} />
      </Link>
      <div className="product-body">
        <span className="product-cat">{categoryName ? t(categoryName) : t("Medicine")}</span>
        <h3><Link to={href}>{p.name}</Link></h3>
        <p className="product-ingredient">{t(p.active_ingredient)}</p>
        {p.pharmacy_name && !fromStore && (
          <p className="product-seller">
            {p.offer_count > 1
              ? t("{n} pharmacies sell this", { n: p.offer_count })
              : t("Sold by {name}", { name: p.pharmacy_name })}
          </p>
        )}
        <div className="product-meta">
          {p.stock_quantity <= 5 && <StockNote stock={p.stock_quantity} />}
          {p.is_controlled && <span className="sr-only">{t("Prescription")}</span>}
        </div>
        <div className="product-foot">
          <span className="price">{p.offer_count > 1 && <small className="price-from">{t("from")} </small>}{money(p.price)}</span>
          {canBuy && (
            <button className="btn small" disabled={p.stock_quantity <= 0} onClick={() => add(p)}>
              {p.stock_quantity > 0 ? t("Add to cart") : t("Sold out")}
            </button>
          )}
        </div>
      </div>
    </article>
  );
}
