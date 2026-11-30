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


def test_playground_format_invalid_payload_not_json(test_client):
    """Non-JSON body should return 400 (parse failure) or 500, never crash."""
    res = test_client.post(
        "/api/format",
        data="this is not json",
        content_type="application/json",
    )
    assert res.status_code in (400, 500)
    data = res.get_json()
    assert data is not None
    assert "error" in data


def test_playground_format_empty_body(test_client):
    """Empty body should not crash the endpoint."""
    res = test_client.post(
        "/api/format",
        data="",
        content_type="application/json",
    )
    assert res.status_code in (200, 400, 500)
    data = res.get_json()
    assert data is not None


def test_playground_format_missing_source(test_client):
    """Missing 'source' field defaults to empty string; JSON empty is invalid -> 400."""
    res = test_client.post(
        "/api/format",
        data=json.dumps({"language": "json"}),
        content_type="application/json",
    )
    assert res.status_code == 400
    data = res.get_json()
    assert data["error"] is not None


def test_playground_format_unsupported_language(test_client):
    """Unsupported language should return 400 with a clear error."""
    res = test_client.post(
        "/api/format",
        data=json.dumps({"source": "x = 1", "language": "nonexistent-lang"}),
        content_type="application/json",
    )
    assert res.status_code == 400
    data = res.get_json()
    assert data["error"] is not None


def test_playground_format_invalid_json_returns_400(test_client):
    """Invalid JSON source should return 400 with parse error message."""
    res = test_client.post(
        "/api/format",
        data=json.dumps({"source": "{not json", "language": "json"}),
        content_type="application/json",
    )
    assert res.status_code == 400
    data = res.get_json()
    assert data["error"] is not None
    assert data["formatted"] is None


def test_playground_format_never_returns_500_for_bad_input(test_client):
    """Malformed payloads should never produce a raw 500 HTML page."""
    res = test_client.post(
        "/api/format",
        data=json.dumps({"source": "<>", "language": "json"}),
        content_type="application/json",
    )
    assert res.status_code in (200, 400)
    assert res.content_type == "application/json"
    data = res.get_json()
    assert "error" in data or "formatted" in data
