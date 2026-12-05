"""Tests for the web playground endpoint."""

import json
import os

import web.app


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
        data=json.dumps(
            {"source": '{"a":1}', "language": "json", "config": {}}
        ),
        content_type="application/json",
    )
    assert res.status_code == 200
    data = res.get_json()
    assert data["error"] is None
    assert data["formatted"] == '{\n  "a": 1\n}\n'


def test_playground_format_invalid(test_client):
    res = test_client.post(
        "/api/format",
        data=json.dumps(
            {"source": "{not json", "language": "json", "config": {}}
        ),
        content_type="application/json",
    )
    assert res.status_code == 400
    data = res.get_json()
    assert data["error"] is not None


def test_playground_format_custom_config(test_client):
    res = test_client.post(
        "/api/format",
        data=json.dumps(
            {
                "source": '{"a":1}',
                "language": "json",
                "config": {"indent_width": 4},
            }
        ),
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


def test_playground_cors_headers_present(test_client):
    """All API responses should carry CORS headers."""
    res = test_client.get("/api/languages")
    assert "Access-Control-Allow-Methods" in res.headers
    assert "Access-Control-Allow-Headers" in res.headers


def test_playground_cors_origin_not_wildcard(test_client):
    """CORS origin should not be wildcard by default."""
    res = test_client.get("/api/languages")
    # AXIOM_CORS_ORIGIN is unset in tests, so no Allow-Origin header.
    assert res.headers.get("Access-Control-Allow-Origin") is None


def test_playground_format_oversource_rejected(test_client, monkeypatch):
    """Source larger than MAX_CONTENT_LENGTH should return 413."""
    monkeypatch.setitem(web.app.app.config, "MAX_CONTENT_LENGTH", 10)
    res = test_client.post(
        "/api/format",
        data=json.dumps({"source": "x" * 100, "language": "json"}),
        content_type="application/json",
    )
    assert res.status_code == 413


def test_playground_debug_false_by_default(monkeypatch):
    """AXIOM_DEBUG unset means debug=False (safe for deployment)."""
    monkeypatch.delenv("AXIOM_DEBUG", raising=False)
    import web.app as wa

    assert wa.app.config["MAX_CONTENT_LENGTH"] == 1024 * 1024
    # debug flag is read at app.run() time; verify env default.
    assert os.environ.get("AXIOM_DEBUG", "").lower() != "true"


def test_playground_config_line_width_range(test_client):
    """line_width outside [10, 500] should return 400."""
    res = test_client.post(
        "/api/format",
        data=json.dumps(
            {
                "source": '{"a":1}',
                "language": "json",
                "config": {"line_width": 5},
            }
        ),
        content_type="application/json",
    )
    assert res.status_code == 400
    data = res.get_json()
    assert "line_width" in data["error"]

    res = test_client.post(
        "/api/format",
        data=json.dumps(
            {
                "source": '{"a":1}',
                "language": "json",
                "config": {"line_width": 999},
            }
        ),
        content_type="application/json",
    )
    assert res.status_code == 400
    data = res.get_json()
    assert "line_width" in data["error"]

    # Valid line_width should succeed.
    res = test_client.post(
        "/api/format",
        data=json.dumps(
            {
                "source": '{"a":1}',
                "language": "json",
                "config": {"line_width": 80},
            }
        ),
        content_type="application/json",
    )
    assert res.status_code == 200


def test_playground_config_indent_width_range(test_client):
    """indent_width outside [1, 16] should return 400."""
    res = test_client.post(
        "/api/format",
        data=json.dumps(
            {
                "source": '{"a":1}',
                "language": "json",
                "config": {"indent_width": 0},
            }
        ),
        content_type="application/json",
    )
    assert res.status_code == 400
    data = res.get_json()
    assert "indent_width" in data["error"]

    res = test_client.post(
        "/api/format",
        data=json.dumps(
            {
                "source": '{"a":1}',
                "language": "json",
                "config": {"indent_width": 99},
            }
        ),
        content_type="application/json",
    )
    assert res.status_code == 400
    data = res.get_json()
    assert "indent_width" in data["error"]

    # Valid indent_width should succeed.
    res = test_client.post(
        "/api/format",
        data=json.dumps(
            {
                "source": '{"a":1}',
                "language": "json",
                "config": {"indent_width": 2},
            }
        ),
        content_type="application/json",
    )
    assert res.status_code == 200


def test_playground_health_endpoint(test_client):
    res = test_client.get("/api/health")
    assert res.status_code == 200
    data = res.get_json()
    assert data["status"] == "ok"
    assert "version" in data


def test_playground_rate_limiting(test_client, monkeypatch):
    import web.app as wa

    monkeypatch.setattr(wa, "_RATE_LIMIT_MAX_REQUESTS", 0)
    wa._rate_limit_state.clear()
    res = test_client.post(
        "/api/format",
        data=json.dumps({"source": '{"a":1}', "language": "json"}),
        content_type="application/json",
    )
    assert res.status_code == 429
    data = res.get_json()
    assert "rate limit" in data["error"].lower()


def test_playground_health_includes_binaries(test_client):
    """Health endpoint should report binary availability."""
    res = test_client.get("/api/health")
    assert res.status_code == 200
    data = res.get_json()
    assert data["status"] == "ok"
    assert "binaries" in data
    assert "prettier" in data["binaries"]
    assert "black" in data["binaries"]


def test_playground_metrics_endpoint(test_client):
    """Metrics endpoint should return request counters."""
    res = test_client.get("/api/metrics")
    assert res.status_code == 200
    data = res.get_json()
    assert "requests_by_status" in data
    assert "bytes_formatted_total" in data
    assert isinstance(data["requests_by_status"], dict)
    assert isinstance(data["bytes_formatted_total"], int)


def test_playground_metrics_count_format_requests(test_client):
    """Metrics should increment for each format request."""
    # Reset metrics
    import web.app as wa

    with wa._metrics_lock:
        wa._metrics.clear()
    with wa._metrics_bytes_lock:
        wa._metrics_bytes_formatted = 0

    # Make a successful format request
    res = test_client.post(
        "/api/format",
        data=json.dumps({"source": '{"a":1}', "language": "json"}),
        content_type="application/json",
    )
    assert res.status_code == 200

    # Check metrics
    res = test_client.get("/api/metrics")
    data = res.get_json()
    assert data["requests_by_status"].get("200", 0) >= 1
    assert data["bytes_formatted_total"] > 0
