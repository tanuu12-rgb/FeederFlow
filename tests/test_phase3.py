"""Tests for Phase 3: DBSCAN pooled pickup clustering."""

from __future__ import annotations

from fastapi.testclient import TestClient

from backend.main import app
from backend.pooling import cluster_pooled_pickups


def test_pooling_threshold_confirmed_vs_not_enough():
    res_default = cluster_pooled_pickups(station_id="vanaz", num_riders=300, seed=42, min_riders=4)
    assert res_default["simulated"] is True
    assert res_default["summary"]["total_pickup_zones"] >= 1
    assert res_default["summary"]["confirmed_runs"] >= 1
    assert res_default["summary"]["not_enough_riders_runs"] >= 1

    for run in res_default["runs"]:
        assert run["simulated"] is True
        assert run["estimated_cost_per_rider_inr"] >= 15
        if run["rider_count"] >= 4:
            assert run["status"] == "confirmed"
        else:
            assert run["status"] == "not enough riders"
            assert "not enough riders" in run["recommendation"].lower()

    # Raising min_riders reduces confirmed runs, and > total riders yields 0 confirmed runs
    res_higher = cluster_pooled_pickups(station_id="vanaz", num_riders=300, seed=42, min_riders=10)
    assert res_higher["summary"]["confirmed_runs"] < res_default["summary"]["confirmed_runs"]

    res_strict = cluster_pooled_pickups(station_id="vanaz", num_riders=300, seed=42, min_riders=301)
    assert res_strict["summary"]["confirmed_runs"] == 0


def test_pooling_api_endpoint():
    client = TestClient(app)
    resp = client.get("/api/pooling?station_id=swargate&num_riders=250&min_riders=4")
    assert resp.status_code == 200
    data = resp.json()
    assert data["simulated"] is True
    assert data["station_id"] == "swargate"
    assert len(data["pickup_points"]) >= 1

