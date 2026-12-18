import { useEffect, useRef, useState } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import { askAssistant, assistantStatus, getProduct, productOffers } from "../api";
import { distanceKm, km, placeOf, useMyLocation } from "../geo";
import { useAuth } from "../AuthContext";
import { useCart } from "../CartContext";
import { ErrorBox } from "../components/ui";
import ProductImage from "../components/ProductImage";
import { StockNote } from "../components/ProductCard";
import { CartIcon, TruckIcon } from "../components/Icons";
import useCategories from "../useCategories";
import { money } from "../format";
import useDeliveryFee from "../useDeliveryFee";
import { lang, t } from "../i18n";

const SUGGESTIONS = [
  "What is it used for?", "How much should I take?", "Can children take it?",
  "What are the side effects?", "Can I drink alcohol with it?", "Can I take it while pregnant?",
];
// How many earlier questions and answers are sent with a follow-up question.
const HISTORY_TURNS = 4;
const SOURCE_LABEL = { ai: "AI pharmacist", offline: "From the leaflet (AI offline)", safety_rule: "Safety notice" };

export default function ProductPage() {
  const delivery = useDeliveryFee();
  const { id } = useParams();
  const [search] = useSearchParams();
  const fromStore = search.get("store") === "1"; // opened from a pharmacy's store page: keep that pharmacy
  const [product, setProduct] = useState(null);
  const [error, setError] = useState(null);
  const [qty, setQty] = useState(1);
  const [offers, setOffers] = useState(null);
  const [chosenId, setChosenId] = useState(null);
  const { location, locate, busy: locating, error: locError } = useMyLocation();
  const { add } = useCart();
  const { user } = useAuth();
  const { nameOf } = useCategories();

  useEffect(() => {
    setProduct(null);
    setError(null);
    setQty(1);
    setOffers(null);
    setChosenId(fromStore ? Number(id) : null);
    getProduct(id).then(setProduct).catch(setError);
    productOffers(id).then(setOffers).catch(() => setOffers([]));
  }, [id, fromStore]);

  // Every pharmacy selling this medicine. With your location, the nearest comes first.
  const ranked = (offers || []).map((o) => ({ ...o, distance: distanceKm(location, placeOf(o)) }))
    .sort((a, b) => (a.stock_quantity <= 0) - (b.stock_quantity <= 0)
      || (location ? (a.distance ?? 1e9) - (b.distance ?? 1e9) : 0) || a.price - b.price);
  const fallback = ranked.find((o) => o.stock_quantity > 0) || ranked[0];
  const chosen = ranked.find((o) => o.id === chosenId) || fallback;

  if (error) return <><ErrorBox error={error} /><Link to="/medicines">{t("Back to medicines")}</Link></>;
  if (!product) return <div className="product-hero skeleton" style={{ height: 420 }} />;

  const canBuy = !user || user.role === "customer";
  const cat = nameOf(product.category_id);
  const offer = chosen || product; // the pharmacy you buy from
  const max = Math.min(100, offer.stock_quantity);

  return (
    <>
      <nav className="breadcrumb" aria-label={t("Breadcrumb")}>
        <Link to="/">{t("Home")}</Link><span>/</span><Link to="/medicines">{t("Medicines")}</Link><span>/</span>
        {cat && <><Link to={`/medicines?category=${product.category_id}`}>{t(cat)}</Link><span>/</span></>}
        <span aria-current="page">{product.name}</span>
      </nav>

      <section className="product-hero">
        <div className="product-gallery">
          <ProductImage product={product} categoryName={cat} />
          {product.image_credit && <p className="photo-credit">{credit(product.image_credit)}</p>}
        </div>
        <div className="product-info">
          {cat && <span className="product-cat">{t(cat)}</span>}
          <h1>{product.name}</h1>
          <p className="muted">{t("Active ingredient:")} <strong>{t(product.active_ingredient)}</strong></p>
          <div className="price-row">
            <span className="price big">{money(offer.price)}</span>
            <StockNote stock={offer.stock_quantity} />
          </div>
          {offer.pharmacy_name && (
            <p className="sold-by">{t("Sold by")} <Link to={`/pharmacies/${offer.pharmacy_id}`}><strong>{offer.pharmacy_name}</strong></Link>
              {offer.pharmacy_district && <span className="muted">, {offer.pharmacy_district}</span>}
              {offer.distance != null && <span className="muted"> ({t("{d} from you", { d: km(offer.distance) })})</span>}</p>
          )}

          {product.is_controlled && (
            <div className="alert warn">
              <strong>{t("Prescription medicine.")}</strong> {t("After checkout, upload your prescription. A pharmacist approves it before you can pay.")}
            </div>
          )}

          {canBuy && offer.stock_quantity > 0 && (
            <div className="buy-row">
              <div className="stepper" role="group" aria-label={t("Quantity")}>
                <button onClick={() => setQty((q) => Math.max(1, q - 1))} aria-label={t("Less")}>−</button>
                <input type="number" min="1" max={max} value={qty}
                  onChange={(e) => setQty(Math.max(1, Math.min(max, Number(e.target.value) || 1)))} aria-label={t("Quantity")} />
                <button onClick={() => setQty((q) => Math.min(max, q + 1))} aria-label={t("More")}>+</button>
              </div>
              <button className="btn big grow" onClick={() => add(offer, qty)}>
                <CartIcon size={18} /> {t("Add to cart")}
              </button>
            </div>
          )}

          <ul className="perks">
            <li><TruckIcon size={18} /> {t("Delivery to all 81 provinces, free on orders over {amount}. Order before 15:00 and it ships today.", { amount: money(delivery.free_over) })}</li>
          </ul>
        </div>
      </section>

      {ranked.length > 0 && (
        <section className="card offers" aria-labelledby="offers-title">
          <div className="title-row">
            <div>
              <h2 id="offers-title">{ranked.length === 1 ? t("Sold by 1 pharmacy") : t("Sold by {n} pharmacies", { n: ranked.length })}</h2>
              <p className="muted small-text">
                {location ? t("Nearest first. Choose the pharmacy you want to buy from.") : t("Cheapest first. Share your location to see the nearest pharmacy.")}
              </p>
            </div>
            {!location && (
              <button type="button" className="btn outline small" onClick={locate} disabled={locating}>
                {locating ? t("Finding you…") : t("Use my location")}
              </button>
            )}
          </div>
          {locError && <p className="alert warn">{t("We couldn't get your location. You can still choose a pharmacy from the list.")}</p>}
          <div className="offer-list" role="radiogroup" aria-label={t("Choose a pharmacy")}>
            {ranked.map((o) => {
              const on = chosen && o.id === chosen.id;
              const out = o.stock_quantity <= 0;
              return (
                <label key={o.id} className={`offer-row${on ? " selected" : ""}${out ? " out" : ""}`}>
                  <input type="radio" name="offer" checked={!!on} disabled={out}
                    onChange={() => { setChosenId(o.id); setQty(1); }} />
                  <span className="offer-store">
                    <strong>{o.pharmacy_name || t("E-Pharma")}</strong>
                    <span className="muted small-text">
                      {o.pharmacy_district}{o.distance != null && <>, {km(o.distance)}</>}
                    </span>
                  </span>
                  <span className="offer-stock"><StockNote stock={o.stock_quantity} /></span>
                  <span className="price">{money(o.price)}</span>
                </label>
              );
            })}
          </div>
        </section>
      )}

      <div className="product-page">
        <section className="card">
          <h2>{t("Patient leaflet")}</h2>
          <Leaflet text={lang() === "tr" && product.leaflet_text_tr ? product.leaflet_text_tr : product.leaflet_text} />
          <p className="muted small-text">{t("Always read the full leaflet and ask your pharmacist if you are not sure.")}</p>
        </section>
        <Assistant product={product} />
      </div>
    </>
  );
}

function Assistant({ product }) {
  const { user } = useAuth();
  const [messages, setMessages] = useState([]);
  const [question, setQuestion] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const [mode, setMode] = useState(null); // "ai" or "offline"
  const chatRef = useRef(null);

  useEffect(() => {
    assistantStatus().then((s) => setMode(s.mode)).catch(() => setMode(null));
  }, []);

  // A new product starts a new chat.
  useEffect(() => { setMessages([]); setError(null); }, [product.id]);

  // Keep the newest message in view (scrolls only the chat box, not the page).
  useEffect(() => {
    const el = chatRef.current;
    if (el) el.scrollTop = el.scrollHeight;
  }, [messages, busy]);

  const ask = async (text) => {
    const q = text.trim();
    if (q.length < 2 || busy) return;
    setQuestion("");
    setError(null);
    // Earlier questions + answers of this chat, so a follow-up like "and for children?" makes sense.
    const history = [];
    messages.forEach((m, i) => {
      const next = messages[i + 1];
      if (m.from === "user" && next && next.from === "bot") history.push({ question: m.text, answer: next.answer });
    });
    setMessages((m) => [...m, { from: "user", text: q }]);
    setBusy(true);
    try {
      const reply = await askAssistant(product.id, q, history.slice(-HISTORY_TURNS));
      setMessages((m) => [...m, { from: "bot", ...reply }]);
    } catch (e) {
      setError(e);
    } finally {
      setBusy(false);
    }
  };

  return (
    <aside className="card assistant">
      <div className="assistant-head">
        <h2>{t("Ask the AI assistant")}</h2>
        {mode === "ai" && <span className="ai-mode on" title={t("Answers are written by AI, using this medicine's leaflet and general medicine knowledge")}>{t("AI on")}</span>}
        {mode === "offline" && (
          <span className="ai-mode off" title={t("No AI key in backend/.env: answers quote the leaflet")}>{t("Offline mode")}</span>
        )}
      </div>
      <p className="muted small-text">
        {t("Ask anything about")} <strong>{product.name}</strong>{t(": how much to take, side effects, food, alcohol, children. It doesn't diagnose, and for prescription medicines your doctor decides the dose.")}
      </p>

      {!user ? (
        <div className="empty">
          <p><Link to="/login">{t("Log in")}</Link> {t("or")} <Link to="/register">{t("sign up")}</Link> {t("to ask questions.")}</p>
        </div>
      ) : (
        <>
          <div className="chat" aria-live="polite" ref={chatRef}>
            {messages.length === 0 && (
              <div className="suggestions">
                {SUGGESTIONS.map((s) => (
                  <button key={s} className="chip" onClick={() => ask(t(s))}>{t(s)}</button>
                ))}
              </div>
            )}
            {messages.map((m, i) =>
              m.from === "user" ? (
                <div key={i} className="bubble user">{m.text}</div>
              ) : (
                <div key={i} className={`bubble bot ${m.is_emergency ? "emergency" : ""}`}>
                  <span className="source">{SOURCE_LABEL[m.source] ? t(SOURCE_LABEL[m.source]) : m.source}</span>
                  <p>{m.answer}</p>
                  <p className="disclaimer">{t(m.disclaimer)}</p>
                </div>
              )
            )}
            {busy && (
              <div className="bubble bot typing" aria-label={t("The assistant is writing")}>
                <span className="dot" /><span className="dot" /><span className="dot" />
              </div>
            )}
          </div>
          {messages.length > 0 && !busy && (
            <div className="chat-tools">
              {SUGGESTIONS.filter((s) => !messages.some((m) => m.text === t(s))).slice(0, 3).map((s) => (
                <button key={s} className="chip small" onClick={() => ask(t(s))}>{t(s)}</button>
              ))}
              <button className="link-btn" onClick={() => { setMessages([]); setError(null); }}>{t("New chat")}</button>
            </div>
          )}
          <ErrorBox error={error} />
          <form className="ask-row" onSubmit={(e) => { e.preventDefault(); ask(question); }}>
            <input
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder={t("Type your question…")}
              maxLength={1000}
              aria-label={t("Your question")}
            />
            <button className="btn" disabled={busy || question.trim().length < 2}>{t("Ask")}</button>
          </form>
        </>
      )}
    </aside>
  );
}

// Photo credit line, with the standard words in Turkish when the site is in TR.
function credit(text) {
  if (lang() !== "tr") return text;
  return text.replace(/^Photo:/, "Fotoğraf:").replace(", via Wikimedia Commons (background removed)", ", Wikimedia Commons üzerinden (arka planı kaldırıldı)")
    .replace("public domain", "kamu malı");
}

// Shows the leaflet with its section names ("What it is for:", "Warnings:" ...) in bold.
function Leaflet({ text }) {
  if (!text) return <p className="leaflet">{t("No leaflet text yet.")}</p>;
  return (
    <div className="leaflet">
      {text.split("\n").filter((l) => l.trim()).map((line, i) => {
        const m = line.match(/^([^:.]{2,40}):\s(.*)$/);
        return m ? <p key={i}><strong>{m[1]}:</strong> {m[2]}</p> : <p key={i}>{line}</p>;
      })}
    </div>
  );
}
