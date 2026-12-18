# E-Pharma frontend (React + Vite)

The website for E-Pharma. It talks to the FastAPI backend in `../backend`.

## Run it (Windows)

You need **Node.js 20 or newer** (`node -v` to check) and the backend running.

1. Terminal 1, the backend:
   ```
   cd backend
   .venv\Scripts\activate
   uvicorn app.main:app --reload
   ```
2. Terminal 2, the frontend:
   ```
   cd frontend
   npm install
   npm run dev
   ```
   `npm install` is only needed the first time (and when `package.json` changes).
3. Open **http://localhost:5173**. Log in with a demo account (the login page has buttons for them).

The backend address is `http://127.0.0.1:8000` by default. To change it, copy `.env.example` to `.env` and edit `VITE_API_URL`.

## Pages

| Address | Who | What |
|---|---|---|
| `/` | everyone | Home: search, categories, a few featured medicines |
| `/medicines` | everyone | All medicines: search by name or active ingredient, filter by category and Rx, sort |
| `/products/:id` | everyone | Medicine details, leaflet, add to cart, **AI assistant** chat (needs login) |
| `/login`, `/register` | everyone | Log in ("Keep me logged in" = 7 days) / create an account (a customer) |
| `/account` | logged in | My account: details, change name, change password, log out |
| `/cart` | customer | Cart (kept in the browser), delivery address (81 provinces) with expected delivery date, checkout |
| `/orders`, `/orders/:id` | customer | Order status steps, prescription upload (PDF/PNG, 5 MB), pay by card (simulated) or cash on delivery, expected delivery |
| `/requests` | customer | Ask for a rare or foreign medicine and follow its status |
| `/pharmacist`, `/admin`, `/sell` | - | Moved to the E-Pharma Panel (`../frontend-panel`, http://localhost:5174). These old addresses open the panel. |

## Code layout

```
src/
  api.js            every backend call (one function per route)
  AuthContext.jsx   logged-in user, login/logout (JWT kept in localStorage)
  CartContext.jsx   the cart
  App.jsx           routes and role checks
  components/       header/footer layout, small shared pieces
  pages/            one file per page
  styles.css        all styling
```
