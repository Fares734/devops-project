"""Observability: JSON logs, Prometheus metrics and OpenTelemetry tracing."""

import json
import logging
import os
import time

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from prometheus_client import Counter, Histogram

REQUESTS = Counter("http_requests_total", "HTTP requests", ["method", "route", "status"])
LATENCY = Histogram("http_request_duration_seconds", "HTTP request latency", ["method", "route"])
# Headers recommended by OWASP ZAP for an API (rules 10021, 90004, 10049)
SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "Cross-Origin-Resource-Policy": "same-origin",
    "Cache-Control": "no-store",
}


class JsonFormatter(logging.Formatter):
    """One JSON object per line, easy to parse by Loki, ELK, CloudWatch..."""

    def format(self, record: logging.LogRecord) -> str:
        entry = {
            "time": self.formatTime(record, "%Y-%m-%dT%H:%M:%S%z"),
            "level": record.levelname,
            "message": record.getMessage(),
            **getattr(record, "fields", {}),
        }
        if record.exc_info:
            entry["error"] = self.formatException(record.exc_info)
        return json.dumps(entry)


handler = logging.StreamHandler()
handler.setFormatter(JsonFormatter())
logger = logging.getLogger("api")
logger.handlers, logger.propagate = [handler], False
logger.setLevel(os.getenv("LOG_LEVEL", "INFO"))


def setup_tracing(app: FastAPI) -> None:
    resource = Resource.create({"service.name": os.getenv("OTEL_SERVICE_NAME", "devops-api")})
    provider = TracerProvider(resource=resource)
    if os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT"):  # e.g. http://jaeger:4318
        provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
    trace.set_tracer_provider(provider)
    FastAPIInstrumentor.instrument_app(app, excluded_urls="health,metrics")


def instrument(app: FastAPI) -> None:
    setup_tracing(app)

    @app.middleware("http")
    async def observe(request: Request, call_next):
        start = time.perf_counter()
        trace_id = format(trace.get_current_span().get_span_context().trace_id, "032x")
        fields = {"method": request.method, "path": request.url.path, "trace_id": trace_id}
        try:
            response = await call_next(request)
        except Exception:
            logger.exception("unhandled error", extra={"fields": fields})
            response = JSONResponse({"detail": "Internal Server Error"}, status_code=500)
        duration = time.perf_counter() - start
        # Route template (/items/{item_id}) keeps metric cardinality low.
        route = getattr(request.scope.get("route"), "path", "unmatched")
        status = response.status_code
        REQUESTS.labels(request.method, route, status).inc()
        LATENCY.labels(request.method, route).observe(duration)
        level = {5: logging.ERROR, 4: logging.WARNING}.get(status // 100, logging.INFO)
        fields.update(status=status, duration_ms=round(duration * 1000, 2))
        logger.log(level, "request", extra={"fields": fields})
        response.headers.update(SECURITY_HEADERS | {"X-Trace-Id": trace_id})
        return response
