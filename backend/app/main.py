import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

import app.models  # noqa: F401  (registers all tables)
from app.core.config import get_settings
from app.core.database import Base, SessionLocal, engine
from app.core.observability import APP_INFO, metrics_response, observe_requests, setup_logging
from app.core.schema_upgrade import add_missing_columns
from app.routers import (admin, assistant, auth, delivery, imports, marketplace_admin, orders, pharmacies,
                         prescriptions, products, seller)
from app.services.marketplace import ensure_house_pharmacy, tidy_demo_data
from app.services.product_images import MEDIA_PREFIX, image_dir

settings = get_settings()
setup_logging(settings.log_format, settings.log_level)
logger = logging.getLogger("epharma")
APP_VERSION = "0.1.0"


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Development convenience: create tables if they don't exist.
    # Later this can be replaced by migrations (e.g. Alembic).
    Base.metadata.create_all(bind=engine)
    added = add_missing_columns(engine)
    if added:
        logger.warning("Database upgraded for the marketplace (new columns: %s)", ", ".join(added))
    with SessionLocal() as db:
        if ensure_house_pharmacy(db):
            logger.warning("Older products and orders were moved to the house pharmacy.")
        tidy_demo_data(db)
    APP_INFO.labels(APP_VERSION, settings.app_owner).set(1)
    logger.info("E-Pharma API started (owner: %s)", settings.app_owner,
                extra={"owner": settings.app_owner, "version": APP_VERSION})
    if settings.ai_enabled:
        logger.warning("AI assistant: ON, using %s", settings.llm_model)
    else:
        logger.warning("AI assistant: OFFLINE (no LLM_API_KEY in backend/.env), "
                       "answers are leaflet quotes. Run  python check_ai.py  for help.")
    yield
    logger.info("E-Pharma API stopped")


app = FastAPI(title=settings.app_name, version=APP_VERSION, lifespan=lifespan)

# Counts, times and logs every request (see app/core/observability.py).
app.middleware("http")(observe_requests)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for r in (auth.router, products.router, orders.router, prescriptions.router,
          imports.router, assistant.router, admin.router, delivery.router,
          pharmacies.router, seller.router, marketplace_admin.router):
    app.include_router(r)

# Product photos uploaded in the admin panel, e.g. http://127.0.0.1:8000/media/products/ab12....jpg
# (prescriptions are NOT here: they stay private in UPLOAD_DIR).
app.mount(MEDIA_PREFIX.rstrip("/"), StaticFiles(directory=str(image_dir())), name="product-images")


@app.get("/health", tags=["health"])
def health(response: Response):
    """Status of the app and its database. Docker and the CI pipeline use this."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        database = "ok"
    except Exception:  # noqa: BLE001
        logger.error("Health check: the database is not reachable", exc_info=True)
        database = "error"
    healthy = database == "ok"
    if not healthy:
        response.status_code = 503
    return {"status": "ok" if healthy else "error", "database": database,
            "ai_assistant": "on" if settings.ai_enabled else "offline", "version": APP_VERSION}


@app.get("/metrics", tags=["health"], include_in_schema=False)
def metrics():
    """Prometheus metrics (request count, response time, errors, business events)."""
    return metrics_response()


if settings.demo_endpoints:
    import asyncio
    import random

    @app.get("/demo/slow", tags=["demo"])
    async def demo_slow(seconds: float = 1.5):
        """A deliberately slow request, to see it in the response-time panel."""
        seconds = max(0.0, min(seconds, 5.0))
        await asyncio.sleep(seconds)
        logger.warning("Slow demo request took %.1f s", seconds, extra={"duration_s": seconds})
        return {"slept_seconds": seconds}

    @app.get("/demo/error", tags=["demo"])
    def demo_error():
        """A deliberate server error (HTTP 500), to see it in the error panel and the error logs."""
        logger.error("Demo error: simulated failure while reading the stock database",
                     extra={"error_code": "DEMO_STOCK_DB", "random_id": random.randint(1000, 9999)})
        raise HTTPException(500, "Simulated server error (demo)")
