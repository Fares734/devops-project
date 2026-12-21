import json
import logging

import pytest
from fastapi.testclient import TestClient

from app import main
from app.observability import JsonFormatter

client = TestClient(main.app, raise_server_exceptions=False)


@pytest.fixture
def api_logs(caplog):
    """Capture les logs JSON du logger 'api' (propagate=False, donc on s'y branche)."""
    logger = logging.getLogger("api")
    logger.addHandler(caplog.handler)
    yield caplog
    logger.removeHandler(caplog.handler)


def test_metrics_endpoint_exposes_counter_and_histogram():
    client.get("/health")
    client.get("/items/9999")
    body = client.get("/metrics").text
    assert 'http_requests_total{method="GET",route="/health",status="200"}' in body
    # le template de route est utilisé, pas l'id réel
    assert 'route="/items/{item_id}",status="404"' in body
    assert "http_request_duration_seconds_bucket" in body


def test_unknown_path_is_labelled_unmatched():
    client.get("/does-not-exist")
    assert 'route="unmatched",status="404"' in client.get("/metrics").text


def test_request_log_is_json_with_trace_id(api_logs):
    r = client.get("/items")
    record = api_logs.records[-1]
    entry = json.loads(JsonFormatter().format(record))
    assert entry["message"] == "request"
    assert entry["method"] == "GET" and entry["path"] == "/items" and entry["status"] == 200
    assert entry["duration_ms"] >= 0
    assert len(entry["trace_id"]) == 32 and entry["trace_id"] != "0" * 32
    assert r.headers["X-Trace-Id"] == entry["trace_id"]


def test_client_error_logged_as_warning(api_logs):
    client.get("/items/9999")
    assert api_logs.records[-1].levelname == "WARNING"


def test_unhandled_error_returns_500_and_is_logged(api_logs):
    @main.app.get("/boom")
    def boom():
        raise RuntimeError("boom")

    r = client.get("/boom")
    assert r.status_code == 500
    assert r.json() == {"detail": "Internal Server Error"}
    levels = [rec.levelname for rec in api_logs.records]
    assert levels[-2:] == ["ERROR", "ERROR"]  # exception + log de requête
    assert "RuntimeError" in api_logs.text


def test_security_headers_on_every_response():
    for r in (client.get("/health"), client.get("/items/9999"), client.post("/items", json={})):
        assert r.headers["X-Content-Type-Options"] == "nosniff"
        assert r.headers["Cross-Origin-Resource-Policy"] == "same-origin"
        assert r.headers["Cache-Control"] == "no-store"
