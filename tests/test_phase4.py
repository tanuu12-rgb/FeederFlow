"""Tests for Phase 4: feeder bus fleet allocation."""

from __future__ import annotations

from fastapi.testclient import TestClient

from backend.allocation import allocate_fleet
from backend.main import app


def test_allocation_respects_fleet_size_and_increases_coverage():
    res_zero = allocate_fleet(fleet_size=0)
    assert res_zero["simulated"] is True
    assert res_zero["totals"]["covered_band_riders"]["central"] == 0
    assert res_zero["totals"]["uncovered_band_riders"]["central"] > 0

    res_small = allocate_fleet(fleet_size=2)
    res_large = allocate_fleet(fleet_size=15)
    assert res_large["totals"]["covered_band_riders"]["central"] >= res_small["totals"]["covered_band_riders"]["central"]

    # Check per-band fleet constraint
    for band in ("morning_peak", "midday", "evening_peak"):
        band_buses = sum(a["buses_allocated"] for a in res_small["allocations"] if a["time_band"] == band)
        assert band_buses <= 2


def test_below_threshold_recommends_shared_auto_or_shuttle():
    res = allocate_fleet(fleet_size=12)
    below = [a for a in res["allocations"] if a["below_bus_threshold"]]
    assert len(below) >= 1
    for item in below:
        assert "shared auto" in item["recommended_mode"].lower() or "shuttle" in item["recommended_mode"].lower()
        assert item["buses_allocated"] == 0
        assert item["headway_min"] is None


def test_allocation_api_endpoint():
    client = TestClient(app)
    resp = client.get("/api/allocation?fleet_size=8")
    assert resp.status_code == 200
    data = resp.json()
    assert data["simulated"] is True
    assert data["fleet_size"] == 8
    assert len(data["allocations"]) == 9  # 3 stations x 3 time bands

