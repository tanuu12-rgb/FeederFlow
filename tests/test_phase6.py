"""Tests for Phase 6: commuter option comparison and pooled ride registration."""

from __future__ import annotations

from fastapi.testclient import TestClient

from backend.main import app


def test_commuter_options_returns_4_modes_with_wait_ranges():
    client = TestClient(app)
    resp = client.get("/api/commuter/options?station_id=vanaz&distance_km=1.5")
    assert resp.status_code == 200
    data = resp.json()
    assert data["estimated"] is True
    assert data["simulated"] is True
    assert len(data["options"]) == 4

    modes = {o["mode"]: o for o in data["options"]}
    assert set(modes.keys()) == {"walk", "shared_auto", "pooled_shuttle", "feeder_bus"}
    for key in ("shared_auto", "pooled_shuttle", "feeder_bus"):
        low, high = modes[key]["wait_range_min"]
        assert low < high  # Wait range, not a single number
        assert modes[key]["estimated"] is True


def test_commuter_register_returns_slot_and_status():
    client = TestClient(app)
    resp = client.post(
        "/api/commuter/register",
        json={"station_id": "vanaz", "departure_time": "08:35", "min_riders": 4},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["simulated"] is True
    assert data["status"] in {"confirmed", "not enough riders"}
    assert "slot_time" in data
    assert "assigned_pickup_label" in data

