"""Axiom web playground backend.

Serves the playground UI and exposes a /format JSON endpoint that uses the
same Axiom API as the CLI, guaranteeing identical results.
"""

from __future__ import annotations

import json
from flask import Flask, request, jsonify, send_from_directory

from axiom.api import Axiom
from axiom.errors import FormatterError

app = Flask(__name__, static_folder="static", static_url_path="/static")
axiom = Axiom()


@app.get("/")
def index():
    return send_from_directory(app.static_folder, "playground.html")


@app.get("/api/languages")
def languages():
    return jsonify({"languages": sorted(axiom.languages)})


@app.get("/api/config/defaults")
def config_defaults():
    return jsonify(axiom.config.to_dict())


@app.post("/api/format")
def format_endpoint():
    payload = request.get_json(silent=True) or {}
    source = payload.get("source", "")
    language = payload.get("language", "json")
    config_data = payload.get("config", {})

    config = Axiom().config.__class__.from_dict(config_data) \
        if config_data else axiom.config
    engine_axiom = Axiom(config=config)

    try:
        formatted = engine_axiom.format_string(source, language)
        return jsonify({"formatted": formatted, "error": None})
    except FormatterError as exc:
        return jsonify({"formatted": None, "error": str(exc)}), 400
    except Exception as exc:  # noqa: BLE001 — playground must never crash
        return jsonify({"formatted": None, "error": f"Unexpected error: {exc}"}), 500


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
