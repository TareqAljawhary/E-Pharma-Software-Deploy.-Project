import { Navigate, Route, Routes, useLocation } from "react-router-dom";
import Layout from "./components/Layout";
import { useAuth } from "./AuthContext";
import Catalogue from "./pages/Catalogue";
import ProductPage from "./pages/ProductPage";
import Login from "./pages/Login";
import Register from "./pages/Register";
import Cart from "./pages/Cart";
import Orders from "./pages/Orders";
import OrderDetail from "./pages/OrderDetail";
import ImportRequests from "./pages/ImportRequests";
import Pharmacies from "./pages/Pharmacies";
import PharmacyStore from "./pages/PharmacyStore";
import NotFound from "./pages/NotFound";
import Account from "./pages/Account";
import { t } from "./i18n";
import { PANEL_URL } from "./links";

// Shows the page only to logged-in users with one of the given roles.
function RequireRole({ roles, children }) {
  const { user, loading, loggedOut } = useAuth();
  const location = useLocation();
  if (loading) return <p className="muted">{t("Loading…")}</p>;
  // Not logged in: go to the login page, and come back here after logging in.
  if (!user && loggedOut) return <Navigate to="/" replace />;
  if (!user) return <Navigate to="/login" replace state={{ from: location.pathname + location.search }} />;
  if (roles && !roles.includes(user.role)) return <Navigate to="/" replace />;
  return children;
}

// Old addresses of the pharmacy and admin pages: they now live in the E-Pharma Panel, a separate website.
function ToPanel({ path }) {
  window.location.replace(PANEL_URL + path);
  return <p className="muted">{t("Opening the E-Pharma Panel…")}</p>;
}

export default function App() {
  return (
    <Routes>
      {/* Login and sign-up are simple pages of their own, without the shop header and footer. */}
      <Route path="/login" element={<Login />} />
      <Route path="/register" element={<Register />} />
      <Route path="*" element={<Shop />} />
    </Routes>
  );
}

function Shop() {
  return (
    <Layout>
      <Routes>
        <Route path="/" element={<Catalogue />} />
        <Route path="/medicines" element={<Catalogue all />} />
        <Route path="/account" element={<RequireRole><Account /></RequireRole>} />
        <Route path="/products/:id" element={<ProductPage />} />
        <Route path="/cart" element={<Cart />} />
        <Route path="/orders" element={<RequireRole roles={["customer"]}><Orders /></RequireRole>} />
        <Route path="/orders/:id" element={<RequireRole roles={["customer"]}><OrderDetail /></RequireRole>} />
        <Route path="/requests" element={<RequireRole roles={["customer"]}><ImportRequests /></RequireRole>} />
        <Route path="/pharmacist" element={<ToPanel path="/pharmacy" />} />
        <Route path="/pharmacies" element={<Pharmacies />} />
        <Route path="/pharmacies/:id" element={<PharmacyStore />} />
        <Route path="/sell" element={<ToPanel path="/apply" />} />
        <Route path="/admin" element={<ToPanel path="/admin" />} />
        <Route path="*" element={<NotFound />} />
      </Routes>
    </Layout>
  );
}
