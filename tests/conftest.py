"""Pytest fixture providing a Flask test client for the playground app."""

import pytest

from web.app import app


@pytest.fixture
def test_client():
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client
