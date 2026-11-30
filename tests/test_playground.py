"""Tests for the web playground endpoint."""

import json

from axiom import Axiom


def test_playground_languages_endpoint(test_client):
    res = test_client.get("/api/languages")
    assert res.status_code == 200
    data = res.get_json()
    assert "json" in data["languages"]
    assert "yaml" in data["languages"]


def test_playground_config_defaults_endpoint(test_client):
    res = test_client.get("/api/config/defaults")
    assert res.status_code == 200
    data = res.get_json()
    assert data["line_width"] == 80
    assert data["indent_width"] == 2


def test_playground_format_json(test_client):
    res = test_client.post(
        "/api/format",
        data=json.dumps({"source": '{"a":1}', "language": "json", "config": {}}),
        content_type="application/json",
    )
    assert res.status_code == 200
    data = res.get_json()
    assert data["error"] is None
    assert data["formatted"] == '{\n  "a": 1\n}\n'


def test_playground_format_invalid(test_client):
    res = test_client.post(
        "/api/format",
        data=json.dumps({"source": "{not json", "language": "json", "config": {}}),
        content_type="application/json",
    )
    assert res.status_code == 400
    data = res.get_json()
    assert data["error"] is not None


def test_playground_format_custom_config(test_client):
    res = test_client.post(
        "/api/format",
        data=json.dumps({
            "source": '{"a":1}',
            "language": "json",
            "config": {"indent_width": 4},
        }),
        content_type="application/json",
    )
    assert res.status_code == 200
    data = res.get_json()
    assert data["formatted"] == '{\n    "a": 1\n}\n'


def test_playground_index_returns_html(test_client):
    res = test_client.get("/")
    assert res.status_code == 200
    assert "text/html" in res.content_type
