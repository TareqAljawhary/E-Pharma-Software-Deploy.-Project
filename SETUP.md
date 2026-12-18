# E-Pharma: how to run it

E-Pharma is an online pharmacy (our graduation project, İstanbul Nişantaşı University).
**Backend:** Python 3.12, FastAPI, SQLAlchemy (SQLite in development, PostgreSQL possible), JWT + bcrypt, pytest.
**Frontend:** two React + Vite websites: the **shop** for customers (`frontend/`, port 5173) and the
**E-Pharma Panel** for pharmacies and admins (`frontend-panel/`, port 5174). Both use the same backend and database. **AI assistant:** Claude API (Anthropic), with safety rules and an offline fallback.

## First time only (Windows)

You need **Python 3.12** and **Node.js 20 or newer**.

Backend (in the VS Code terminal, from the project folder):
```
cd backend
py -3.12 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python seed.py
```
Shop (a second terminal):
```
cd frontend
npm install
```
E-Pharma Panel (a third terminal):
```
cd frontend-panel
npm install
```

## Every time

- Terminal 1: `cd backend`, then `.venv\Scripts\activate`, then `uvicorn app.main:app --reload`
- Terminal 2: `cd frontend`, then `npm run dev` (the shop)
- Terminal 3: `cd frontend-panel`, then `npm run dev` (the E-Pharma Panel)
- Shop for customers: **http://localhost:5173**. Panel for pharmacies and admins: **http://localhost:5174**.
  The API documentation is at **http://127.0.0.1:8000/docs**.

## Two websites, one backend

| | Shop | E-Pharma Panel |
|---|---|---|
| Folder | `frontend/` | `frontend-panel/` |
| Address | http://localhost:5173 | http://localhost:5174 |
| Who logs in | customers | pharmacists and admins |
| What | browse, cart, orders, prescriptions upload, rare medicine requests, AI chat | admin dashboard, pharmacy verification, all orders, sales and commission, products, users, audit log; the pharmacy's dashboard, prescriptions, orders, products, store details |

The login is checked by the backend: the shop sends `portal=shop` and the panel `portal=panel` to `POST /auth/login`,
and the wrong role gets a clear message (403). Each site keeps its own login, so you can be logged in as a customer in
the shop and as an admin in the panel at the same time. New pharmacists apply at **http://localhost:5174/apply**
(linked from the shop's footer, "Open your pharmacy store"). The panel re-uses the shop's shared code (API calls,
translations, map, product photos) through the `@shop` shortcut in `frontend-panel/vite.config.js`.

## Demo accounts (made by `seed.py`)

| Role | E-mail | Password | Name shown |
|---|---|---|---|
| Customer | customer@epharma.test | Customer12345 | Ayşe Yılmaz |
| Pharmacist | pharmacist@epharma.test | Pharma12345 | Mehmet Kaya |
| Admin | admin@epharma.test | Admin12345 | Elif Demir |

The customer button is on the shop's login page, the pharmacist and admin buttons on the panel's login page. Test card: **4242 4242 4242 4242**, any future date, any CVV.
For the prescription, upload any PNG or PDF up to 5 MB.

## Accounts

Anyone can create a customer account with **Sign up** (top right). Accounts are saved in the database (`epharma.db`),
passwords only as bcrypt hashes. The login stays after a page refresh. With **Keep me logged in** it lasts 7 days
(`REMEMBER_ME_DAYS` in `.env`), without it until the browser is closed. Click your name (top right) for **My account**:
change your name or password. The arrow icon next to it logs you out.

**Roles:** sign-up always creates a **customer** (the API refuses a `role` field). Only an admin can create pharmacist
or admin accounts and change anyone's role, in the **E-Pharma Panel > Users & roles**. An admin can't change their own role or
turn off their own account, and there is always at least one active admin. Role changes work at once and are written to the audit log.

## AI assistant

There are two chats:
- **On every medicine page:** questions about that medicine (how much to take, children, food, alcohol, side effects ...).
- **"Ask AI" button, bottom right of every shop page:** general medicine and health questions. It can suggest medicines
  from the shop, shown as clickable cards.

Both need a logged-in account. With a key, Claude answers in a natural, friendly tone, using the medicine's leaflet plus
general, well-established medicine knowledge. Without a key, the assistant runs in **offline mode** (leaflet quotes, keyword search).

1. Create a key at https://platform.claude.com/keys/api-keys (the account needs a little credit: Settings > Billing).
2. Open `backend\.env` and put the key after `LLM_API_KEY=` (no spaces, no quotes). `LLM_MODEL` picks the model (e.g. `claude-haiku-5-5`).
3. Run `python check_ai.py` in the backend folder. It says **SUCCESS** or tells you what is wrong.
4. Restart uvicorn. The chat shows **AI on**.

`.env` is in `.gitignore`, so the key is never pushed to GitHub. Never put the key in `.env.example` or in the code.

How it stays safe: real emergencies (overdose, can't breathe, chest pain ...) get a short "call 112" message, it never
diagnoses, doses stay within the standard maximum, and for prescription medicines the dose is left to the doctor.
The emergency and diagnosis rules run in Python before the AI, so the AI can't override them. Only the question, the
chat so far, the leaflet and the shop's medicine list are sent to the AI, never names, e-mails, orders or prescriptions.

## Tests

```
cd backend
.venv\Scripts\activate
python -m pytest -q
```
147 tests. They never call the real AI.

## Updating an existing database

`python seed.py` on a database that already has data adds nothing new, but it updates the built-in leaflets to the
fuller version (unless an admin edited them) and gives the demo accounts their names. To start completely fresh,
stop uvicorn, delete `backend\epharma.db`, and run `python seed.py`.

## Each year

Add the next year's bayram dates to `MOVING_HOLIDAYS` in `backend/app/services/delivery.py` (2026 and 2027 are in).
