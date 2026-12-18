"""Health endpoint, Prometheus metrics and JSON logs."""
import json
import logging

from app.core.observability import JsonFormatter


def test_health_reports_app_and_database(client):
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["database"] == "ok"
    assert "version" in body


def test_metrics_endpoint_counts_requests(client):
    client.get("/products")
    client.get("/this-page-does-not-exist")
    r = client.get("/metrics")
    assert r.status_code == 200
    text = r.text
    assert "http_requests_total" in text
    assert 'route="/products"' in text
    # unknown URLs share one label instead of creating a new series each time
    assert 'route="unmatched",status="404"' in text
    assert "http_request_duration_seconds_bucket" in text


def test_failed_login_is_counted(client):
    client.post("/auth/login", data={"username": "nobody@t.io", "password": "wrong"})
    assert 'epharma_events_total{action="LOGIN_FAILED"}' in client.get("/metrics").text


def test_log_lines_are_json_with_extra_fields():
    record = logging.LogRecord("epharma.access", logging.WARNING, __file__, 1, "GET %s -> %s", ("/x", 404), None)
    record.status = 404
    line = json.loads(JsonFormatter().format(record))
    assert line["level"] == "warning"
    assert line["message"] == "GET /x -> 404"
    assert line["status"] == 404
    assert line["service"] == "epharma-backend"
