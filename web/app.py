"""Axiom web playground backend.

Serves the playground UI and exposes a /format JSON endpoint that uses the
same Axiom API as the CLI, guaranteeing identical results.
"""

from __future__ import annotations

import os

from flask import Flask, Response, jsonify, request, send_from_directory

from axiom.api import Axiom
from axiom.errors import FormatterError

app = Flask(__name__, static_folder="static", static_url_path="/static")
axiom = Axiom()

#: Maximum request body size (1 MB). Larger payloads are rejected by Flask
#: with a 413 Request Entity Too Large before reaching the handler.
app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024

#: Allowed CORS origins. "" means same-origin only; set via AXIOM_CORS_ORIGIN
#: environment variable for deployment.
CORS_ORIGIN = os.environ.get("AXIOM_CORS_ORIGIN", "")


def _cors_headers(response: Response) -> Response:
    if CORS_ORIGIN:
        response.headers["Access-Control-Allow-Origin"] = CORS_ORIGIN
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    return response


@app.get("/")
def index():
    return _cors_headers(send_from_directory(app.static_folder, "playground.html"))


@app.get("/api/languages")
def languages():
    return _cors_headers(jsonify({"languages": sorted(axiom.languages)}))


@app.get("/api/config/defaults")
def config_defaults():
    return _cors_headers(jsonify(axiom.config.to_dict()))


@app.post("/api/format")
def format_endpoint():
    payload = request.get_json(silent=True) or {}
    source = payload.get("source", "")
    language = payload.get("language", "json")
    config_data = payload.get("config", {})

    # Reject sources larger than the configured limit (defense in depth;
    # Flask also rejects oversized request bodies with 413).
    if len(source) > app.config["MAX_CONTENT_LENGTH"]:
        return _cors_headers(
            jsonify(
                {
                    "formatted": None,
                    "error": f"Source exceeds {app.config['MAX_CONTENT_LENGTH']} bytes",
                }
            )
        ), 413

    config_data = payload.get("config", {})
    config = (
        Axiom().config.__class__.from_dict(config_data) if config_data else axiom.config
    )

    # Validate config ranges to prevent extreme values.
    if config.line_width < 10 or config.line_width > 500:
        return _cors_headers(
            jsonify(
                {
                    "formatted": None,
                    "error": "line_width must be between 10 and 500",
                }
            )
        ), 400
    if config.indent_width < 1 or config.indent_width > 16:
        return _cors_headers(
            jsonify(
                {
                    "formatted": None,
                    "error": "indent_width must be between 1 and 16",
                }
            )
        ), 400

    engine_axiom = Axiom(config=config)

    try:
        formatted = engine_axiom.format_string(source, language)
        return _cors_headers(jsonify({"formatted": formatted, "error": None}))
    except FormatterError as exc:
        return _cors_headers(jsonify({"formatted": None, "error": str(exc)})), 400
    except Exception as exc:  # noqa: BLE001 — playground must never crash
        return _cors_headers(
            jsonify({"formatted": None, "error": f"Unexpected error: {exc}"})
        ), 500


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=os.environ.get("AXIOM_DEBUG", "").lower() == "true",
    )
