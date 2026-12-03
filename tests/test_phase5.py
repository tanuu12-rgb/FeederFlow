"""Tests for Phase 5: built frontend serving and operator dashboard APIs."""

from __future__ import annotations

from fastapi.testclient import TestClient

from backend.main import FRONTEND_DIST, app


def test_frontend_dist_served_and_operator_apis_ready():
    assert (FRONTEND_DIST / "index.html").exists()
    client = TestClient(app)

    r_home = client.get("/")
    assert r_home.status_code == 200
    assert "FeederFlow Pune" in r_home.text

    r_meta = client.get("/api/meta")
    assert r_meta.status_code == 200
    assert r_meta.json()["simulated"] is True

