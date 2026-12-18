import { useEffect, useState } from "react";
import { Link, NavLink, useLocation, useNavigate, useSearchParams } from "react-router-dom";
import { useAuth } from "../AuthContext";
import { useCart } from "../CartContext";
import useCategories from "../useCategories";
import Logo from "./Logo";
import ChatWidget from "./ChatWidget";
import { CartIcon, CheckIcon, LogoutIcon, SearchIcon } from "./Icons";
import { LangSwitch, t } from "../i18n";
import { PANEL_URL } from "../links";

export default function Layout({ children }) {
  const { user, logout } = useAuth();
  const { count } = useCart();
  const { categories } = useCategories();
  const navigate = useNavigate();
  const location = useLocation();
  const [params] = useSearchParams();
  const [q, setQ] = useState(params.get("q") || "");
  const [toast, setToast] = useState(null); // { text, cart: true/false }
  const role = user?.role;
  const shopper = !user || role === "customer";

  useEffect(() => { setQ(params.get("q") || ""); }, [params]);
  useEffect(() => { window.scrollTo(0, 0); }, [location.pathname]);

  // Short messages at the bottom: "Added to cart", "You are logged out", "Welcome ...".
  useEffect(() => {
    let timer;
    const show = (text, cart) => { setToast({ text, cart }); clearTimeout(timer); timer = setTimeout(() => setToast(null), 2600); };
    const onAdded = (e) => show(e.detail, true);
    const onToast = (e) => show(e.detail, false);
    window.addEventListener("epharma:added", onAdded);
    window.addEventListener("epharma:toast", onToast);
    return () => {
      window.removeEventListener("epharma:added", onAdded);
      window.removeEventListener("epharma:toast", onToast);
      clearTimeout(timer);
    };
  }, []);

  const search = (e) => {
    e.preventDefault();
    navigate(q.trim() ? `/medicines?q=${encodeURIComponent(q.trim())}` : "/medicines");
  };

  // Which menu item gets the green underline.
  const path = location.pathname;
  const active = {
    home: path === "/",
    medicines: path === "/medicines" || path.startsWith("/products/"),
    pharmacies: path.startsWith("/pharmacies"),
    prescription: path.startsWith("/orders"),
  };
  // Clicking the page you are already on scrolls back to the top (instead of doing nothing).
  const toTop = () => window.scrollTo({ top: 0, behavior: "smooth" });
  const cls = (on) => (on ? "active" : undefined);

  return (
    <div className="app">
      <header className={user ? "header signed-in" : "header"}>
        <div className="container header-inner">
          <Link to="/" className="brand" aria-label={t("E-Pharma home")}><Logo size={44} /></Link>

          <form className="header-search" onSubmit={search} role="search">
            <SearchIcon size={20} />
            <input type="search" value={q} onChange={(e) => setQ(e.target.value)} placeholder={t("Search medicines or active ingredients")} aria-label={t("Search medicines")} />
            <button className="btn" type="submit">{t("Search")}</button>
          </form>

          <div className="header-actions">
            {shopper && (
              <Link to="/cart" className="cart-link" aria-label={t("Cart, {n} items", { n: count })}>
                <span className="cart-icon"><CartIcon size={24} />{count > 0 && <span className="badge-count">{count}</span>}</span>
                <span className="cart-text">{t("Cart")}</span>
              </Link>
            )}
            {user ? (
              <div className="account-chip">
                <Link to="/account" className="account-link-chip" title={t("My account ({email})", { email: user.email })}>
                  <span className="avatar">{user.full_name.slice(0, 1).toUpperCase()}</span>
                  <span className="account-text"><small>{t("Hello,")}</small><strong>{user.full_name.split(" ")[0]}</strong></span>
                </Link>
                <button className="icon-btn" onClick={() => { navigate("/"); logout(); }} aria-label={t("Log out")} title={t("Log out")}>
                  <LogoutIcon size={18} />
                </button>
              </div>
            ) : (
              <div className="auth-buttons">
                <Link to="/login" className="btn outline small">{t("Log in")}</Link>
                <Link to="/register" className="btn small">{t("Sign up")}</Link>
              </div>
            )}
          </div>
        </div>
        <div className="nav-bar">
          <div className="container nav-row">
          <nav className="main-nav" aria-label={t("Main")}>
            <Link to="/" className={cls(active.home)} onClick={toTop}>{t("Home")}</Link>
            <Link to="/medicines" className={cls(active.medicines)} onClick={toTop}>{t("Medicines")}</Link>
            <Link to="/pharmacies" className={cls(active.pharmacies)} onClick={toTop}>{t("Pharmacies")}</Link>
            {shopper && (
              <Link to="/orders" className={cls(active.prescription)} onClick={toTop}>{t("Upload Prescription")}</Link>
            )}
            {shopper && <NavLink to="/requests" onClick={toTop}>{t("Rare Medicines")}</NavLink>}
          </nav>
          {/* Pharmacists apply on the E-Pharma Panel (account + documents in one form). */}
          <a className="nav-sell" href={`${PANEL_URL}/apply`}>{t("Sell on E-Pharma")}</a>
          <LangSwitch />
          </div>
        </div>
      </header>

      <main className="container main">{children}</main>

      <footer className="footer">
        <div className="container footer-grid">
          <div className="footer-brand">
            <span className="footer-logo"><Logo size={40} /></span>
          </div>
          <div>
            <h4>{t("Shop")}</h4>
            <Link to="/medicines">{t("All medicines")}</Link>
            <Link to="/pharmacies">{t("Pharmacies near you")}</Link>
            {categories.slice(0, 4).map((c) => <Link key={c.id} to={`/medicines?category=${c.id}`}>{t(c.name)}</Link>)}
          </div>
          <div>
            <h4>{t("Your account")}</h4>
            {user ? (
              <>
                {shopper && <Link to="/orders">{t("My orders")}</Link>}
                {shopper && <Link to="/requests">{t("Rare medicine requests")}</Link>}
                <Link to="/account">{t("My account")}</Link>
              </>
            ) : (
              <>
                <Link to="/login">{t("Log in")}</Link>
                <Link to="/register">{t("Sign up")}</Link>
              </>
            )}
            {shopper && <Link to="/cart">{t("Cart")}</Link>}
          </div>
          <div>
            <h4>{t("For pharmacists")}</h4>
            {/* The pharmacy and admin dashboards are a separate website: the E-Pharma Panel. */}
            <a href={`${PANEL_URL}/apply`}>{t("Open your pharmacy store")}</a>
            <a href={PANEL_URL}>{t("Pharmacy and admin login")}</a>
          </div>
          <div>
            <h4>{t("Payment")}</h4>
            <span>Visa, Mastercard, Troy</span>
            <span>{t("Cash on delivery")}</span>
          </div>
        </div>
        <div className="footer-bottom">
          <div className="container">
            <p>© {new Date().getFullYear()} {t("E-Pharma, a graduation project at İstanbul Nişantaşı University.")}</p>
            <p>{t("Educational prototype: no real medicines are sold and payments are simulated. Product photos by Wikimedia Commons contributors, credited on each product page.")}</p>
            <p>{t("Photo: pharmacist by Rhoda Baer (National Cancer Institute, public domain), via Wikimedia Commons.")}</p>
          </div>
        </div>
      </footer>

      <ChatWidget />

      {toast && (
        <div className="toast" role="status">
          <CheckIcon size={18} />
          {toast.cart ? (
            <><span><strong>{toast.text}</strong> {t("added to cart")}</span><Link to="/cart">{t("View cart")}</Link></>
          ) : (
            <span>{toast.text}</span>
          )}
        </div>
      )}
    </div>
  );
}
