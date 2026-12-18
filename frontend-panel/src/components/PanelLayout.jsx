import { useEffect, useState } from "react";
import { NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "@shop/AuthContext";
import { LangSwitch, t } from "@shop/i18n";
import { SHOP_URL } from "@shop/links";
import { LogoMark } from "@shop/components/Logo";
import { usePharmacy } from "../PharmacyContext";
import {
  BoxIcon, ChartIcon, DashboardIcon, ExternalIcon, FileIcon, InboxIcon, LogIcon, LogoutIcon, MenuIcon, OrdersIcon,
  PinIcon, RxIcon, StoreIcon, UserIcon, UsersIcon,
} from "./PanelIcons";

// The sidebar menu for each role. `end` = only active on exactly this address.
const ADMIN_MENU = [
  { group: null, items: [{ to: "/admin", label: "Dashboard", icon: DashboardIcon, end: true }] },
  { group: "Marketplace", items: [
    { to: "/admin/pharmacies", label: "Pharmacies", icon: StoreIcon },
    { to: "/admin/orders", label: "Orders", icon: OrdersIcon },
    { to: "/admin/sales", label: "Sales & commission", icon: ChartIcon },
  ] },
  { group: "Catalogue", items: [
    { to: "/admin/products", label: "Products", icon: BoxIcon },
    { to: "/admin/requests", label: "Import requests", icon: InboxIcon },
  ] },
  { group: "System", items: [
    { to: "/admin/users", label: "Users & roles", icon: UsersIcon },
    { to: "/admin/audit", label: "Audit log", icon: LogIcon },
  ] },
];
const PHARMACY_MENU = [
  { group: null, items: [{ to: "/pharmacy", label: "Dashboard", icon: DashboardIcon, end: true }] },
  { group: "Sales", items: [
    { to: "/pharmacy/prescriptions", label: "Prescriptions", icon: RxIcon },
    { to: "/pharmacy/orders", label: "Orders", icon: OrdersIcon },
  ] },
  { group: "Store", items: [
    { to: "/pharmacy/products", label: "Products", icon: BoxIcon },
    { to: "/pharmacy/store", label: "Store details", icon: PinIcon },
  ] },
];
// A pharmacist whose pharmacy is not verified yet only sees their application.
const APPLICANT_MENU = [{ group: null, items: [{ to: "/pharmacy", label: "Application", icon: FileIcon, end: true }] }];

const ROLE_LABEL = { admin: "Administrator", pharmacist: "Pharmacist" };

export default function PanelLayout() {
  const { user, logout } = useAuth();
  const { pharmacy } = usePharmacy();
  const navigate = useNavigate();
  const location = useLocation();
  const [open, setOpen] = useState(false); // the sidebar on phones

  useEffect(() => { setOpen(false); window.scrollTo(0, 0); }, [location.pathname]);

  const menu = user.role === "admin" ? ADMIN_MENU : pharmacy?.status === "APPROVED" ? PHARMACY_MENU : APPLICANT_MENU;
  const place = user.role === "admin" ? t("E-Pharma team") : pharmacy?.name || t("Pharmacy");

  return (
    <div className={open ? "panel menu-open" : "panel"}>
      <aside className="side" aria-label={t("Panel menu")}>
        <div className="side-brand">
          <LogoMark size={34} />
          <span className="side-brand-text"><strong>E-Pharma</strong><span>{t("Panel")}</span></span>
        </div>
        <div className="side-place">
          <span className="muted">{user.role === "admin" ? t("Signed in as admin") : t("Your pharmacy")}</span>
          <strong>{place}</strong>
        </div>
        <nav className="side-nav">
          {menu.map((g, i) => (
            <div className="side-group" key={g.group || i}>
              {g.group && <span className="side-group-title">{t(g.group)}</span>}
              {g.items.map(({ to, label, icon: Icon, end }) => (
                <NavLink key={to} to={to} end={end}><Icon />{t(label)}</NavLink>
              ))}
            </div>
          ))}
          <div className="side-group">
            <span className="side-group-title">{t("Account")}</span>
            <NavLink to="/account"><UserIcon />{t("My account")}</NavLink>
            <a href={SHOP_URL} target="_blank" rel="noreferrer"><ExternalIcon />{t("Open the shop")}</a>
          </div>
        </nav>
      </aside>
      <button className="side-scrim" aria-label={t("Close menu")} tabIndex={open ? 0 : -1} onClick={() => setOpen(false)} />

      <div className="panel-main">
        <header className="panel-topbar">
          <button className="icon-btn menu-btn" onClick={() => setOpen(!open)} aria-expanded={open} aria-label={t("Menu")}><MenuIcon /></button>
          <div className="topbar-spacer" />
          <LangSwitch />
          <div className="topbar-user">
            <span className="avatar">{user.full_name.slice(0, 1).toUpperCase()}</span>
            <span className="topbar-user-text"><strong>{user.full_name}</strong><small>{t(ROLE_LABEL[user.role] || user.role)}</small></span>
          </div>
          <button className="icon-btn" onClick={() => { navigate("/login"); logout(); }} aria-label={t("Log out")} title={t("Log out")}>
            <LogoutIcon size={18} />
          </button>
        </header>
        <main className="panel-content"><Outlet /></main>
      </div>
    </div>
  );
}

// Page heading used by every panel page: title, one line of help, and buttons on the right.
export function Page({ title, subtitle, actions, children }) {
  useEffect(() => { document.title = `${title} | E-Pharma Panel`; }, [title]);
  return (
    <>
      <div className="page-head">
        <div>
          <h1>{title}</h1>
          {subtitle && <p className="muted">{subtitle}</p>}
        </div>
        {actions && <div className="actions">{actions}</div>}
      </div>
      {children}
    </>
  );
}

// One summary number on a dashboard. Only real numbers from the backend go here.
export function StatCard({ label, value, note, to, tone }) {
  const body = (
    <>
      <span className="stat-card-label">{label}</span>
      <strong className="stat-card-value">{value}</strong>
      {note && <span className={tone ? `stat-card-note ${tone}` : "stat-card-note"}>{note}</span>}
    </>
  );
  return to ? <NavLink to={to} className="stat-card link">{body}</NavLink> : <div className="stat-card">{body}</div>;
}
