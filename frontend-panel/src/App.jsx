import { Navigate, Route, Routes, useLocation } from "react-router-dom";
import { useAuth } from "@shop/AuthContext";
import Account from "@shop/pages/Account";
import { t } from "@shop/i18n";
import PanelLayout, { Page } from "./components/PanelLayout";
import { usePharmacy } from "./PharmacyContext";
import Login from "./pages/Login";
import Apply from "./pages/Apply";
import AdminDashboard from "./pages/AdminDashboard";
import { Audit, Imports, Orders, Products, Users } from "./pages/AdminPanel";
import { PharmacyReview, Sales } from "./pages/AdminMarketplace";
import PharmacyHome, { StoreDetails } from "./pages/PharmacistHome";
import PharmacistQueue from "./pages/PharmacistQueue";
import { SELLER_ORDER_OPS, SELLER_PRODUCT_OPS } from "./pages/AdminPanel";

const HOME = { admin: "/admin", pharmacist: "/pharmacy" };

// Every panel page needs a login. Not logged in: go to the login page and come back afterwards.
function RequireLogin({ children }) {
  const { user, loading, loggedOut } = useAuth();
  const location = useLocation();
  if (loading) return <p className="muted panel-loading">{t("Loading…")}</p>;
  const from = !loggedOut && location.pathname !== "/" ? { from: location.pathname } : undefined;
  if (!user) return <Navigate to="/login" replace state={from} />;
  return children;
}

function Only({ role, children }) {
  const { user } = useAuth();
  return user.role === role ? children : <Navigate to={HOME[user.role]} replace />;
}

// Pharmacy pages that need a verified pharmacy; before that the pharmacist only sees the application.
function Verified({ children }) {
  const { pharmacy } = usePharmacy();
  if (pharmacy === undefined) return <p className="muted">{t("Loading…")}</p>;
  return pharmacy?.status === "APPROVED" ? children : <Navigate to="/pharmacy" replace />;
}

function Home() {
  const { user } = useAuth();
  return <Navigate to={HOME[user.role]} replace />;
}

function NotFound() {
  return <Page title={t("Page not found")} subtitle={t("This address does not exist in the panel.")} />;
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/apply" element={<Apply />} />
      <Route element={<RequireLogin><PanelLayout /></RequireLogin>}>
        <Route index element={<Home />} />
        <Route path="account" element={<Account />} />

        <Route path="admin" element={<Only role="admin"><AdminDashboard /></Only>} />
        <Route path="admin/pharmacies" element={<Only role="admin"><Page title={t("Pharmacies")} subtitle={t("A pharmacist can only sell after you check their diploma, licence and address here.")}><PharmacyReview /></Page></Only>} />
        <Route path="admin/orders" element={<Only role="admin"><Page title={t("Orders")} subtitle={t("Every order on the marketplace, from all pharmacies.")}><Orders /></Page></Only>} />
        <Route path="admin/sales" element={<Only role="admin"><Page title={t("Sales & commission")} subtitle={t("The platform's commission and every pharmacy's sales.")}><Sales /></Page></Only>} />
        <Route path="admin/products" element={<Only role="admin"><Page title={t("Products")} subtitle={t("What every pharmacy sells. Hidden products are not shown in the shop.")}><Products /></Page></Only>} />
        <Route path="admin/requests" element={<Only role="admin"><Page title={t("Import requests")} subtitle={t("Customers ask for rare or foreign medicines. Update the status and leave them a note.")}><Imports /></Page></Only>} />
        <Route path="admin/users" element={<Only role="admin"><Page title={t("Users & roles")}><Users /></Page></Only>} />
        <Route path="admin/audit" element={<Only role="admin"><Page title={t("Audit log")} subtitle={t("Every status change and admin action, newest first.")}><Audit /></Page></Only>} />

        <Route path="pharmacy" element={<Only role="pharmacist"><PharmacyHome /></Only>} />
        <Route path="pharmacy/prescriptions" element={<Only role="pharmacist"><Verified><Page title={t("Prescriptions")} subtitle={t("Orders placed with your pharmacy that include a prescription medicine wait here, oldest first. Open the file, then approve or reject.")}><PharmacistQueue /></Page></Verified></Only>} />
        <Route path="pharmacy/orders" element={<Only role="pharmacist"><Verified><Page title={t("Orders")} subtitle={t("Orders placed with your pharmacy. E-Pharma collects the products from you and delivers them to the customer.")}><Orders ops={SELLER_ORDER_OPS} seller /></Page></Verified></Only>} />
        <Route path="pharmacy/products" element={<Only role="pharmacist"><Verified><Page title={t("Products")} subtitle={t("What your pharmacy sells: price, stock and photo.")}><Products ops={SELLER_PRODUCT_OPS} seller /></Page></Verified></Only>} />
        <Route path="pharmacy/store" element={<Only role="pharmacist"><Verified><Page title={t("Store details")}><StoreDetails /></Page></Verified></Only>} />

        <Route path="*" element={<NotFound />} />
      </Route>
    </Routes>
  );
}
