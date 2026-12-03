"""Tests for Phase 8: health endpoint and deployment artifacts."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from backend.main import app

ROOT_DIR = Path(__file__).resolve().parent.parent


def test_health_endpoint():
    client = TestClient(app)
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_deploy_files_exist():
    assert (ROOT_DIR / "Dockerfile").exists()
    assert (ROOT_DIR / ".dockerignore").exists()
    readme = (ROOT_DIR / "README.md").read_text(encoding="utf-8")
    assert "gcloud run deploy" in readme
    assert "assumptions.json" in readme
    assert "building footprint area" in readme

