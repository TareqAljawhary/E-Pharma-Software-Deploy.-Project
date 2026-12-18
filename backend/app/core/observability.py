"""Observability for E-Pharma: structured JSON logs and Prometheus metrics.

- Every log line is one JSON object (time, level, logger, message + extra fields), so a log tool
  such as Grafana Loki can filter by level and search by field.
- Every HTTP request is counted and timed. Prometheus reads the numbers from GET /metrics.
"""
import json
import logging
import sys
import time
from datetime import datetime, timezone

from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest
from starlette.requests import Request
from starlette.responses import Response

SERVICE_NAME = "epharma-backend"

# Fields of a LogRecord that are not "extra" data, so they are not copied into the JSON line.
_STANDARD_FIELDS = set(vars(logging.makeLogRecord({}))) | {"message", "asctime", "color_message"}


class JsonFormatter(logging.Formatter):
    """Formats a log record as one line of JSON."""

    def format(self, record: logging.LogRecord) -> str:
        line = {
            "time": datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat(timespec="milliseconds"),
            "level": record.levelname.lower(),
            "logger": record.name,
            "service": SERVICE_NAME,
            "message": record.getMessage(),
        }
        # anything passed with logger.info("...", extra={...}) becomes its own JSON field
        for key, value in vars(record).items():
            if key not in _STANDARD_FIELDS and not key.startswith("_"):
                line[key] = value
        if record.exc_info:
            line["exception"] = self.formatException(record.exc_info)
        return json.dumps(line, ensure_ascii=False, default=str)


def setup_logging(log_format: str = "json", level: str = "INFO") -> None:
    """Send the app's and uvicorn's logs to stdout, as JSON (default) or plain text."""
    handler = logging.StreamHandler(sys.stdout)
    if log_format == "json":
        handler.setFormatter(JsonFormatter())
    else:
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)-7s %(name)s: %(message)s"))
    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(level.upper())
    # uvicorn's own loggers go through the same handler. Its access log is switched off because
    # our middleware below writes a richer access line (route, status, duration).
    for name in ("uvicorn", "uvicorn.error"):
        logging.getLogger(name).handlers = []
        logging.getLogger(name).propagate = True
    logging.getLogger("uvicorn.access").disabled = True


# ---- Prometheus metrics ------------------------------------------------------------------
HTTP_REQUESTS = Counter(
    "http_requests_total", "HTTP requests handled by the E-Pharma API",
    ["method", "route", "status"])
HTTP_LATENCY = Histogram(
    "http_request_duration_seconds", "Time spent handling an HTTP request",
    ["method", "route"], buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10))
HTTP_IN_PROGRESS = Gauge("http_requests_in_progress", "HTTP requests being handled right now")
BUSINESS_EVENTS = Counter(
    "epharma_events_total", "Business events in E-Pharma (orders, prescription reviews, logins...)",
    ["action"])
APP_INFO = Gauge("epharma_app_info", "Static information about the running app", ["version", "owner"])

access_log = logging.getLogger("epharma.access")

# These paths are polled all the time by Prometheus and Docker; we count them but do not log them.
_QUIET_PATHS = {"/metrics", "/health"}


def _route_of(request: Request) -> str:
    """The route template, e.g. /orders/{order_id}, so 1000 orders do not make 1000 metric series."""
    route = request.scope.get("route")
    if route is not None and getattr(route, "path", None):
        return route.path
    if request.url.path.startswith("/media/"):
        return "/media/{file}"
    return "unmatched"  # 404s for unknown URLs share one label


async def observe_requests(request: Request, call_next):
    """HTTP middleware: time, count and log every request."""
    start = time.perf_counter()
    HTTP_IN_PROGRESS.inc()
    status = 500
    try:
        response = await call_next(request)
        status = response.status_code
        return response
    except Exception:
        access_log.exception("Unhandled error on %s %s", request.method, request.url.path,
                             extra={"method": request.method, "path": request.url.path})
        raise
    finally:
        duration = time.perf_counter() - start
        HTTP_IN_PROGRESS.dec()
        route = _route_of(request)
        HTTP_REQUESTS.labels(request.method, route, str(status)).inc()
        HTTP_LATENCY.labels(request.method, route).observe(duration)
        if request.url.path not in _QUIET_PATHS:
            level = logging.ERROR if status >= 500 else logging.WARNING if status >= 400 else logging.INFO
            access_log.log(level, "%s %s -> %s in %.0f ms", request.method, request.url.path, status,
                           duration * 1000,
                           extra={"method": request.method, "path": request.url.path, "route": route,
                                  "status": status, "duration_ms": round(duration * 1000, 1),
                                  "client": request.client.host if request.client else None})


def metrics_response() -> Response:
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
