"""Tests for Phase 1: catchments data and demand estimation."""

from __future__ import annotations

from fastapi.testclient import TestClient

from backend.data_loader import load_assumptions, load_catchments, load_stations
from backend.demand import estimate_all_demand, estimate_station_demand
from backend.main import app


def test_stations_and_assumptions_present():
    stations = load_stations()
    assumptions = load_assumptions()
    assert len(stations["stations"]) >= 3
    for s in stations["stations"]:
        assert "verified" in s
        assert "lat" in s and "lng" in s
    assert "_comment" in assumptions
    assert "placeholder" in assumptions["_comment"].lower()


def test_catchments_file_valid():
    catchments = load_catchments()
    assert len(catchments["stations"]) >= 3
    for st in catchments["stations"]:
        assert st["catchment_potential_score"] > 0
        assert len(st["isochrones_geojson"]["features"]) == 2
        assert st["land_use_profile"] in {"residential_heavy", "office_heavy", "mixed"}


def test_demand_returns_ranges_and_respects_profiles():
    assumptions = load_assumptions()
    res_station = {
        "id": "test_res",
        "name": "Test Residential",
        "line": "Purple Line",
        "verified": False,
        "land_use_profile": "residential_heavy",
        "catchment_potential_score": 10000.0,
    }
    off_station = {
        "id": "test_off",
        "name": "Test Office",
        "line": "Aqua Line",
        "verified": False,
        "land_use_profile": "office_heavy",
        "catchment_potential_score": 10000.0,
    }
    res_d = estimate_station_demand(res_station, assumptions)
    off_d = estimate_station_demand(off_station, assumptions)

    # Residential-heavy peaks inbound in the morning
    res_morn_in = next(
        r for r in res_d["demand_rows"]
        if r["time_band"] == "morning_peak" and r["direction"] == "inbound"
    )
    res_morn_out = next(
        r for r in res_d["demand_rows"]
        if r["time_band"] == "morning_peak" and r["direction"] == "outbound"
    )
    assert res_morn_in["riders"]["central"] > res_morn_out["riders"]["central"]
    assert res_morn_in["riders"]["low"] < res_morn_in["riders"]["central"] < res_morn_in["riders"]["high"]

    # Office-heavy flips (peaks outbound in the morning)
    off_morn_in = next(
        r for r in off_d["demand_rows"]
        if r["time_band"] == "morning_peak" and r["direction"] == "inbound"
    )
    off_morn_out = next(
        r for r in off_d["demand_rows"]
        if r["time_band"] == "morning_peak" and r["direction"] == "outbound"
    )
    assert off_morn_out["riders"]["central"] > off_morn_in["riders"]["central"]


def test_demand_api_sensitivity_sliders():
    client = TestClient(app)
    r_base = client.get("/api/demand")
    assert r_base.status_code == 200
    data_base = r_base.json()
    assert data_base["simulated"] is True

    r_high = client.get("/api/demand?conversion_rate=0.16&feeder_share=0.50")
    assert r_high.status_code == 200
    data_high = r_high.json()

    base_top = data_base["ranked_segments"][0]["riders"]["central"]
    high_top = data_high["ranked_segments"][0]["riders"]["central"]
    assert high_top > base_top

