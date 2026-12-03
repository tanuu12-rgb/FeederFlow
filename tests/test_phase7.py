"""Tests for Phase 7: thin Pune Metro basic layer."""

from __future__ import annotations

from fastapi.testclient import TestClient

from backend.main import app


def test_metro_info_two_lines_and_no_realtime():
    client = TestClient(app)
    resp = client.get("/api/metro/info")
    assert resp.status_code == 200
    data = resp.json()
    assert data["estimated"] is True
    assert data["real_time"] is False
    assert len(data["lines"]) == 2
    line_names = {l["line_name"] for l in data["lines"]}
    assert line_names == {"Purple Line", "Aqua Line"}


def test_metro_fare_calculator_same_line_and_interchange():
    client = TestClient(app)
    r_same = client.get("/api/metro/fare?origin=PCMC&destination=Swargate")
    assert r_same.status_code == 200
    d_same = r_same.json()
    assert d_same["estimated"] is True
    assert d_same["real_time"] is False
    assert d_same["station_hops"] == 13
    assert d_same["estimated_fare_inr"] == 35

    r_inter = client.get("/api/metro/fare?origin=Vanaz&destination=Swargate")
    assert r_inter.status_code == 200
    d_inter = r_inter.json()
    assert d_inter["station_hops"] == 11
    assert d_inter["estimated_fare_inr"] == 35

