"""Axiom web playground backend.

Serves the playground UI and exposes a /format JSON endpoint that uses the
same Axiom API as the CLI, guaranteeing identical results.
"""

from __future__ import annotations

import logging
import os
import time
import uuid
from collections import defaultdict
from threading import Lock

from flask import Flask, Response, jsonify, request, send_from_directory

from axiom.api import Axiom
from axiom.config import Config
from axiom.errors import ConfigError, FormatterError

app = Flask(__name__, static_folder="static", static_url_path="/static")
axiom = Axiom()

#: Maximum request body size (1 MB). Larger payloads are rejected by Flask
#: with a 413 Request Entity Too Large before reaching the handler.
app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024

#: Allowed CORS origins. "" means same-origin only; set via AXIOM_CORS_ORIGIN
#: environment variable for deployment.
CORS_ORIGIN = os.environ.get("AXIOM_CORS_ORIGIN", "")

#: Simple in-memory rate limiter: {ip: [timestamps]}.
#: Suitable for single-instance deployment; use Redis for multi-instance.
_RATE_LIMIT_WINDOW_SECONDS = 60
_RATE_LIMIT_MAX_REQUESTS = 60
_rate_limit_state: dict[str, list[float]] = defaultdict(list)
_rate_limit_lock = Lock()

#: Observability counters: {status_code: count}.
_metrics: dict[int, int] = defaultdict(int)
_metrics_lock = Lock()

#: Total bytes of formatted output returned.
_metrics_bytes_formatted = 0
_metrics_bytes_lock = Lock()

logger = logging.getLogger("axiom.playground")


def _record_metric(status_code: int, bytes_formatted: int = 0) -> None:
    """Thread-safe metric counter for status codes and formatted bytes."""
    with _metrics_lock:
        _metrics[status_code] += 1
    with _metrics_bytes_lock:
        global _metrics_bytes_formatted
        _metrics_bytes_formatted += bytes_formatted


def _is_rate_limited(ip: str) -> bool:
    now = time.time()
    with _rate_limit_lock:
        timestamps = _rate_limit_state[ip]
        # Drop timestamps outside the window.
        _rate_limit_state[ip] = [
            t for t in timestamps if now - t < _RATE_LIMIT_WINDOW_SECONDS
        ]
        if len(_rate_limit_state[ip]) >= _RATE_LIMIT_MAX_REQUESTS:
            return True
        _rate_limit_state[ip].append(now)
        return False


def _cors_headers(response: Response) -> Response:
    if CORS_ORIGIN:
        response.headers["Access-Control-Allow-Origin"] = CORS_ORIGIN
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    return response


def _binary_status() -> dict[str, str]:
    """Return availability status of external formatter binaries."""
    import shutil

    return {
        "prettier": (
            "available" if shutil.which("prettier") else "not installed"
        ),
        "black": "available" if shutil.which("black") else "not installed",
    }


@app.get("/")
def index():
    return _cors_headers(
        send_from_directory(app.static_folder, "playground.html")
    )


@app.get("/api/languages")
def languages():
    return _cors_headers(jsonify({"languages": sorted(axiom.languages)}))


@app.get("/api/config/defaults")
def config_defaults():
    return _cors_headers(jsonify(axiom.config.to_dict()))


@app.get("/api/health")
def health():
    """Health endpoint for load balancers / uptime checks."""
    return _cors_headers(
        jsonify(
            {
                "status": "ok",
                "version": "0.1.0",
                "languages": len(axiom.languages),
                "binaries": _binary_status(),
            }
        )
    )


@app.get("/api/metrics")
def metrics():
    """Observability metrics for the playground."""
    with _metrics_lock:
        metrics_copy = dict(_metrics)
    with _metrics_bytes_lock:
        bytes_copy = _metrics_bytes_formatted
    return _cors_headers(
        jsonify(
            {
                "requests_by_status": metrics_copy,
                "bytes_formatted_total": bytes_copy,
            }
        )
    )


@app.post("/api/format")
def format_endpoint():
    request_id = str(uuid.uuid4())
    start = time.time()

    # Simple rate limiting to protect against abuse.
    client_ip = request.remote_addr or "unknown"
    if _is_rate_limited(client_ip):
        logger.warning(
            "rate limit exceeded",
            extra={"request_id": request_id, "ip": client_ip},
        )
        _record_metric(429)
        return (
            _cors_headers(
                jsonify({"formatted": None, "error": "rate limit exceeded"})
            ),
            429,
        )

    payload = request.get_json(silent=True) or {}
    source = payload.get("source", "")
    language = payload.get("language", "json")
    config_data = payload.get("config", {})

    # Reject sources larger than the configured limit (defense in depth;
    # Flask also rejects oversized request bodies with 413).
    if len(source) > app.config["MAX_CONTENT_LENGTH"]:
        logger.warning(
            "source too large",
            extra={
                "request_id": request_id,
                "source_bytes": len(source),
                "limit": app.config["MAX_CONTENT_LENGTH"],
            },
        )
        _record_metric(413)
        return (
            _cors_headers(
                jsonify(
                    {
                        "formatted": None,
                        "error": f"Source exceeds {app.config['MAX_CONTENT_LENGTH']} bytes",
                    }
                )
            ),
            413,
        )

    try:
        config = Config.from_dict(config_data) if config_data else axiom.config
        engine_axiom = Axiom(config=config)
        formatted = engine_axiom.format_string(source, language)
        elapsed = time.time() - start
        logger.info(
            "format success",
            extra={
                "request_id": request_id,
                "language": language,
                "source_bytes": len(source),
                "formatted_bytes": len(formatted),
                "elapsed_seconds": round(elapsed, 6),
            },
        )
        _record_metric(200, len(formatted))
        return _cors_headers(jsonify({"formatted": formatted, "error": None}))
    except ConfigError as exc:
        # Invalid config values (type/range) -> 400 with a clear message.
        logger.warning(
            "config error",
            extra={
                "request_id": request_id,
                "error": exc.message,
            },
        )
        _record_metric(400)
        return (
            _cors_headers(jsonify({"formatted": None, "error": exc.message})),
            400,
        )
    except FormatterError as exc:
        logger.warning(
            "formatter error",
            extra={
                "request_id": request_id,
                "error": str(exc),
            },
        )
        _record_metric(400)
        return (
            _cors_headers(jsonify({"formatted": None, "error": str(exc)})),
            400,
        )
    except Exception as exc:  # noqa: BLE001 — playground must never crash
        return (
            _cors_headers(
                jsonify(
                    {"formatted": None, "error": f"Unexpected error: {exc}"}
                )
            ),
            500,
        )


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=os.environ.get("AXIOM_DEBUG", "").lower() == "true",
    )
