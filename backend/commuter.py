"""
Phase 6: Commuter last-mile option comparison and pooled ride registration.

Computes Walk, Shared Auto, Pooled Shuttle, and Feeder Bus options from
assumptions.json with wait ranges (not single wait numbers) and fare estimates.
"""

from __future__ import annotations

from typing import Any

from backend.data_loader import load_assumptions, load_catchments
from backend.pooling import cluster_pooled_pickups, match_commuter_to_pool


def compare_commuter_options(
    station_id: str = "vanaz",
    pickup_id: str | None = None,
    distance_km: float | None = None,
) -> dict[str, Any]:
    """Return estimated time, wait range, and cost for 4 last-mile modes."""
    assumptions = load_assumptions()
    catchments = load_catchments()

    station = next((s for s in catchments["stations"] if s["id"] == station_id), None)
    if station is None:
        raise ValueError(f"Unknown station_id '{station_id}'")

    pooled = cluster_pooled_pickups(station_id=station_id, num_riders=300, seed=42)
    zones = pooled["pickup_points"]

    selected_zone = None
    if pickup_id:
        selected_zone = next((z for z in zones if z["pickup_id"] == pickup_id), None)
    if selected_zone is None and zones:
        selected_zone = zones[0]

    if distance_km is None:
        distance_km = (
            float(selected_zone["distance_to_station_km"])
            if selected_zone is not None
            else 1.2
        )

    modes_cfg = assumptions["commuter_modes"]
    options: list[dict[str, Any]] = []
    for mode_key in ("walk", "shared_auto", "pooled_shuttle", "feeder_bus"):
        cfg = modes_cfg[mode_key]
        speed_kmh = float(cfg["speed_kmh"])
        travel_min = max(1, round((distance_km / speed_kmh) * 60))
        wait_low, wait_high = int(cfg["wait_min_range"][0]), int(cfg["wait_min_range"][1])
        fare = round(float(cfg["base_fare_inr"]) + float(cfg["per_km_inr"]) * distance_km)

        options.append(
            {
                "mode": mode_key,
                "label": cfg["label"],
                "distance_km": round(distance_km, 2),
                "travel_time_min": travel_min,
                "wait_range_min": [wait_low, wait_high],
                "total_time_range_min": [travel_min + wait_low, travel_min + wait_high],
                "estimated_cost_inr": fare,
                "estimated": True,
            }
        )

    return {
        "simulated": True,
        "estimated": True,
        "station_id": station["id"],
        "station_name": station["name"],
        "selected_pickup": selected_zone,
        "pickup_areas": zones,
        "distance_km": round(distance_km, 2),
        "options": options,
    }


def register_pooled_ride(
    station_id: str,
    departure_time: str,
    pickup_id: str | None = None,
    home_lat: float | None = None,
    home_lng: float | None = None,
    min_riders: int = 4,
) -> dict[str, Any]:
    """Match a commuter's home area and departure time to a pooled pickup slot."""
    if home_lat is None or home_lng is None:
        pooled = cluster_pooled_pickups(station_id=station_id, num_riders=300, seed=42)
        zones = pooled["pickup_points"]
        zone = next((z for z in zones if z["pickup_id"] == pickup_id), None) if pickup_id else None
        if zone is None and zones:
            zone = zones[0]
        if zone is not None:
            home_lat = float(zone["lat"])
            home_lng = float(zone["lng"])
        else:
            catchments = load_catchments()
            st = next(s for s in catchments["stations"] if s["id"] == station_id)
            home_lat = float(st["lat"]) + 0.005
            home_lng = float(st["lng"]) + 0.005

    return match_commuter_to_pool(
        station_id=station_id,
        home_lat=home_lat,
        home_lng=home_lng,
        departure_time=departure_time,
        min_riders=min_riders,
        seed=42,
    )

