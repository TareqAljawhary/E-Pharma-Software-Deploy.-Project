# E-Pharma Panel (React + Vite)

The separate website for **pharmacies and admins**. Customers use the shop in `../frontend`.
Both talk to the same FastAPI backend in `../backend` and the same database.

## Run it (Windows)

The backend must be running (see `../SETUP.md`). Then, in a new terminal:
```
cd frontend-panel
npm install
npm run dev
```
`npm install` is only needed the first time. Open **http://localhost:5174**.

Demo accounts (buttons on the login page): pharmacist `pharmacist@epharma.test` / `Pharma12345`,
admin `admin@epharma.test` / `Admin12345`. A customer account is refused here (the backend checks it).

## Pages

| Address | Who | What |
|---|---|---|
| `/login` | everyone | Panel login (pharmacists and admins only) |
| `/apply` | new pharmacists | Make an account and apply with diploma, licence and map location |
| `/admin` | admin | Dashboard: applications waiting, orders to ship, sales, open import requests |
| `/admin/pharmacies` | admin | Verify, reject or suspend pharmacies |
| `/admin/orders` | admin | All orders, search and filters, ship and mark delivered |
| `/admin/sales` | admin | Sales by pharmacy and the platform commission |
| `/admin/products` | admin | All products, add and edit, photos |
| `/admin/requests` | admin | Rare and foreign medicine requests |
| `/admin/users` | admin | Staff accounts and roles |
| `/admin/audit` | admin | Audit log |
| `/pharmacy` | pharmacist | Dashboard (or the application, until an admin verifies the pharmacy) |
| `/pharmacy/prescriptions` | pharmacist | Prescription review queue |
| `/pharmacy/orders` | pharmacist | The pharmacy's orders |
| `/pharmacy/products` | pharmacist | The pharmacy's products, prices, stock, photos |
| `/pharmacy/store` | pharmacist | Phone, address and map pin |
| `/account` | both | Name and password |

## Shared code

`vite.config.js` points the `@shop` shortcut at `../frontend/src`, so the panel uses the same API calls (`api.js`),
login (`AuthContext.jsx`), EN/TR texts (`i18n.jsx`, `i18n-tr.js`), map and product photos as the shop.
The panel's own files are the sidebar layout (`src/components/PanelLayout.jsx`), its pages (`src/pages`) and its look (`src/panel.css`).
