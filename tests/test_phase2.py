"""Tests for Phase 2: seeded synthetic rider simulation."""

from __future__ import annotations

from fastapi.testclient import TestClient

from backend.main import app
from backend.simulate import simulate_riders


def test_simulate_riders_reproducible_and_tagged():
    run1 = simulate_riders(station_id="vanaz", num_riders=300, seed=42)
    run2 = simulate_riders(station_id="vanaz", num_riders=300, seed=42)
    assert run1["simulated"] is True
    assert run1["count"] == 300
    assert run1["riders"] == run2["riders"]

    for r in run1["riders"]:
        assert r["simulated"] is True
        assert r["origin_station_id"] == "vanaz"
        assert "home_lat" in r and "home_lng" in r
        assert "destination_station" in r
        assert ":" in r["departure_time"]
        assert 0.0 <= r["distance_to_station_km"] <= 3.0


def test_simulate_api_endpoint():
    client = TestClient(app)
    resp = client.get("/api/simulate?station_id=pcmc&num_riders=120&time_band=evening_peak&seed=7")
    assert resp.status_code == 200
    data = resp.json()
    assert data["simulated"] is True
    assert data["count"] == 120
    assert data["station_id"] == "pcmc"
    assert all(r["simulated"] is True for r in data["riders"])

