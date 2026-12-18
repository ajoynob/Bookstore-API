"""Request logging with a request id, written to stdout.

Never log request bodies or the Authorization header.
"""
import logging
import time
import uuid

from flask import Flask, g, request


def register_request_logging(app: Flask, level: str) -> None:
    logging.basicConfig(level=level, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    app.logger.setLevel(level)

    @app.before_request
    def start_timer():
        g.request_id = uuid.uuid4().hex[:12]
        g.started_at = time.perf_counter()

    @app.after_request
    def log_request(response):
        # `g` is empty if the request failed before start_timer ran.
        request_id = g.get("request_id", "-")
        started_at = g.get("started_at")
        duration_ms = (time.perf_counter() - started_at) * 1000 if started_at else 0
        response.headers["X-Request-ID"] = request_id
        app.logger.info(
            "request_id=%s method=%s path=%s status=%s duration_ms=%.1f",
            request_id, request.method, request.path, response.status_code, duration_ms,
        )
        return response
