# E-Pharma: package, deploy and observe

**Software Deployment and Maintenance, Final Assignment (2026-27)**

Software Deployment Project: Tareq Aljawhary (20232022862), Abdulrahman Thabit (20222022693), Mohamad Atrash (20222022443), Marwan Helwani (20222022508)

E-Pharma is an online pharmacy marketplace (our graduation project): customers buy medicines from verified pharmacies,
prescription medicines are locked until a pharmacist approves the uploaded prescription, and an AI assistant explains
leaflets. This repository adds the **deployment and observability** parts:

| Phase | Tool | Files |
|---|---|---|
| Packaging | **Docker + Docker Compose** | `backend/Dockerfile`, `docker/frontend.Dockerfile`, `docker/nginx.conf`, `docker-compose.yml` |
| Deployment (CI/CD) | **GitHub Actions** (+ GitHub Container Registry) | `.github/workflows/ci-cd.yml` |
| Monitoring | **Prometheus + Grafana** (dashboard + alert rules) | `monitoring/prometheus/*`, `monitoring/grafana/**` |
| Logging (bonus) | **Grafana Loki + Grafana Alloy** | `monitoring/loki/loki-config.yml`, `monitoring/alloy/config.alloy` |

![Architecture](docs/architecture.png)

## The application

- **Backend:** Python 3.12, FastAPI, SQLAlchemy, SQLite (in a Docker volume), JWT login. 178 automated tests (pytest).
- **Frontend:** two React + Vite websites served by nginx: the **shop** (customers) and the **E-Pharma Panel** (pharmacies and admins).
- Main API endpoints: `GET /products`, `GET /products/{id}`, `POST /auth/login`, `POST /orders/checkout-split`, `GET /orders`
  (full list at http://localhost:8000/docs).
- **`GET /health`**: status of the app and its database, e.g. `{"status":"ok","database":"ok","ai_assistant":"offline","version":"0.1.0"}` (HTTP 503 if the database fails).
- **`GET /metrics`**: Prometheus metrics: `http_requests_total` (method, route, status), `http_request_duration_seconds` (histogram),
  `http_requests_in_progress`, `epharma_events_total` (logins, failed logins, order and prescription status changes), `epharma_app_info`.
- **Structured JSON logs** on stdout: one JSON object per line with `time`, `level` (info / warning / error), `logger`, `message`
  and extra fields (`method`, `route`, `status`, `duration_ms`, `action`, ...). 2xx/3xx requests are logged as info, 4xx as
  warning, 5xx as error. Code: `backend/app/core/observability.py`.
- **Demo endpoints** (only when `DEMO_ENDPOINTS=true`, which docker-compose sets): `GET /demo/slow?seconds=1.5` (a slow request)
  and `GET /demo/error` (an HTTP 500 with an error log), to show slow requests and errors in the tools.

## Run everything (Docker)

You need **Docker Desktop** (Windows/macOS) or Docker Engine with the Compose plugin (Linux), and about 4 GB of free RAM.

```bash
git clone https://github.com/<your-user>/<this-repo>.git
cd <this-repo>
cp .env.example .env          # Windows cmd: copy .env.example .env
docker compose up -d --build  # first time takes a few minutes
docker compose ps             # all 7 services should be "Up" (backend "healthy")
```

| What | Address | Login |
|---|---|---|
| Shop (customers) | http://localhost:5173 | customer@epharma.test / Customer12345 |
| E-Pharma Panel | http://localhost:5174 | admin@epharma.test / Admin12345, pharmacist@epharma.test / Pharma12345 |
| API docs | http://localhost:8000/docs | |
| Health / metrics | http://localhost:8000/health, http://localhost:8000/metrics | |
| **Grafana** | http://localhost:3000 | admin / value of `GRAFANA_ADMIN_PASSWORD` in `.env` |
| Prometheus | http://localhost:9090 (targets: /targets, alerts: /alerts) | |
| Loki | http://localhost:3100/ready (use it through Grafana) | |
| Alloy | http://localhost:12345 (pipeline graph) | |

The demo accounts and medicines are created automatically on the first start (`seed.py` runs in the container).

### Generate traffic and see the results

```bash
python scripts/traffic.py                # ~1 minute of normal requests + some errors and slow requests
python scripts/traffic.py --errors-only  # only failing requests: fires the EPharmaHighErrorRate alert
```

Then open Grafana (http://localhost:3000). The home dashboard **"E-Pharma - Software Deployment Project - Monitoring"** shows:
backend status, requests per second, server error %, p95 response time, request rate per endpoint, response time
percentiles, responses by status code, business events, the latest **warning and error logs from Loki** (choose the
levels at the top) and the **alerts** that are pending or firing.

**Search logs:** Grafana > Explore > data source **Loki**, for example:

```logql
{service="backend"}                                      # all backend logs
{service="backend", level="error"}                       # filter by level
{service="backend"} |= "demo"                            # search for text
{service="backend"} | json | status >= 400               # parse the JSON and filter on a field
{service="backend"} | json | logger="epharma.audit"      # business events (orders, prescription reviews)
```

**Alert rules** (`monitoring/prometheus/alert-rules.yml`): `EPharmaBackendDown` (backend unreachable for 30 s),
`EPharmaHighErrorRate` (more than 5% 5xx responses), `EPharmaSlowResponses` (p95 above 1 s). Try
`docker compose stop backend` and watch `EPharmaBackendDown` go pending then firing at http://localhost:9090/alerts.

### Stop

```bash
docker compose down       # stop (data is kept in Docker volumes)
docker compose down -v    # stop and delete all data (database, metrics, logs)
```

## CI/CD pipeline (GitHub Actions)

`.github/workflows/ci-cd.yml` runs on every push and pull request to `main` (and by hand from the Actions tab):

1. **Build and test:** install Python 3.12 and the backend packages, run the **pytest** suite (report uploaded as an
   artifact), then build both React websites with Node 22.
2. **Package:** build the three Docker images (backend, shop, panel). On `main` they are **pushed to GitHub Container
   Registry** as `ghcr.io/<owner>/epharma-backend|shop|panel` with the tags `latest` and the commit SHA. The login uses the
   automatic `GITHUB_TOKEN`; no secret has to be created.
3. **Smoke test:** start the stack with `docker compose up --wait`, check `/health`, `/metrics`, both websites, send some
   traffic and check that Prometheus scrapes the backend. Then `docker compose down -v`.

## Secrets

No password, token or key is committed. They come from `.env` (ignored by Git; template: `.env.example`) or from
GitHub secrets: `JWT_SECRET`, `GRAFANA_ADMIN_PASSWORD`, `LLM_API_KEY` (optional, Claude API key for the AI assistant;
without it the assistant answers offline).

## Run without Docker (development)

See [SETUP.md](SETUP.md): backend with `uvicorn app.main:app --reload`, websites with `npm run dev`. Tests:
`cd backend && python -m pytest`. Set `LOG_FORMAT=text` in `backend/.env` for easier-to-read logs in the terminal.

## Repository layout

```
backend/                 FastAPI app, tests, Dockerfile, docker-entrypoint.sh
  app/core/observability.py   JSON logging + Prometheus metrics middleware
frontend/                shop (React + Vite)
frontend-panel/          E-Pharma Panel (React + Vite)
docker/                  Dockerfile and nginx config for both websites
monitoring/
  prometheus/            prometheus.yml (scrape config) + alert-rules.yml
  grafana/               provisioning (data sources, dashboard loader) + dashboards/epharma.json
  loki/                  loki-config.yml
  alloy/                 config.alloy (Docker logs -> Loki)
scripts/traffic.py       traffic generator (normal requests, errors, slow requests)
.github/workflows/       ci-cd.yml
docs/                    architecture diagram
docker-compose.yml       starts the app and all tools
```
