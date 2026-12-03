"""
Phase 3: Pooled pickup clustering engine for FeederFlow Pune.

Clusters simulated riders spatially with DBSCAN (haversine metric) into pickup
points and buckets them into 10-minute departure slots. A run is "confirmed"
only if rider_count >= min_riders (default 4, configurable); otherwise it is
"not enough riders" with a fallback recommendation.
"""

from __future__ import annotations

import math
from collections import defaultdict
from typing import Any

import numpy as np
from sklearn.cluster import DBSCAN

from backend.data_loader import load_assumptions, load_catchments
from backend.simulate import haversine_km, simulate_riders

EARTH_RADIUS_M = 6_371_000.0


def _estimate_shuttle_fare(distance_km: float, fare_cfg: dict[str, float]) -> int:
    raw = float(fare_cfg["base"]) + float(fare_cfg["per_km"]) * distance_km
    return int(round(min(float(fare_cfg["max"]), max(float(fare_cfg["min"]), raw))))


def _format_slot(slot_start_min: int, slot_minutes: int) -> str:
    end_min = slot_start_min + slot_minutes
    return f"{slot_start_min // 60:02d}:{slot_start_min % 60:02d}-{end_min // 60:02d}:{end_min % 60:02d}"


def cluster_pooled_pickups(
    station_id: str = "vanaz",
    num_riders: int = 300,
    time_band: str = "morning_peak",
    seed: int | None = None,
    min_riders: int | None = None,
    max_cluster_radius_m: float | None = None,
) -> dict[str, Any]:
    """Cluster simulated riders into pickup points and 10-minute departure slots."""
    assumptions = load_assumptions()
    catchments = load_catchments()
    pooling_cfg = assumptions["pooling"]

    if min_riders is None:
        min_riders = int(pooling_cfg["min_riders_confirmed"])
    if max_cluster_radius_m is None:
        max_cluster_radius_m = float(pooling_cfg["max_cluster_radius_m"])
    slot_minutes = int(pooling_cfg["slot_minutes"])
    fare_cfg = pooling_cfg["shuttle_fare_inr"]

    sim = simulate_riders(
        station_id=station_id,
        num_riders=num_riders,
        time_band=time_band,
        seed=seed,
    )
    riders = sim["riders"]
    station = next(s for s in catchments["stations"] if s["id"] == station_id)

    if not riders:
        return {
            "simulated": True,
            "station_id": station_id,
            "station_name": station["name"],
            "time_band": time_band,
            "min_riders": min_riders,
            "pickup_points": [],
            "runs": [],
            "summary": {"confirmed_runs": 0, "not_enough_riders_runs": 0, "confirmed_riders": 0, "unconfirmed_riders": 0},
        }

    coords_rad = np.radians([[r["home_lat"], r["home_lng"]] for r in riders])
    eps_rad = float(max_cluster_radius_m) / EARTH_RADIUS_M
    labels = DBSCAN(eps=eps_rad, min_samples=2, metric="haversine").fit_predict(coords_rad)

    clusters: dict[int, list[dict[str, Any]]] = defaultdict(list)
    noise_riders: list[dict[str, Any]] = []
    for rider, lbl in zip(riders, labels):
        if int(lbl) == -1:
            noise_riders.append(rider)
        else:
            clusters[int(lbl)].append(rider)

    pickup_points: list[dict[str, Any]] = []
    runs: list[dict[str, Any]] = []

    for cid in sorted(clusters.keys()):
        c_riders = clusters[cid]
        c_lat = round(sum(r["home_lat"] for r in c_riders) / len(c_riders), 6)
        c_lng = round(sum(r["home_lng"] for r in c_riders) / len(c_riders), 6)
        dist_km = round(haversine_km(c_lat, c_lng, station["lat"], station["lng"]), 2)
        est_cost = _estimate_shuttle_fare(dist_km, fare_cfg)
        pickup_id = f"{station_id}_P{cid + 1:02d}"

        pickup_points.append(
            {
                "pickup_id": pickup_id,
                "label": f"Pickup Zone {cid + 1}",
                "lat": c_lat,
                "lng": c_lng,
                "distance_to_station_km": dist_km,
                "total_riders_in_zone": len(c_riders),
                "estimated_cost_per_rider_inr": est_cost,
                "simulated": True,
            }
        )

        slot_buckets: dict[int, list[dict[str, Any]]] = defaultdict(list)
        for r in c_riders:
            slot_start = (int(r["departure_minutes"]) // slot_minutes) * slot_minutes
            slot_buckets[slot_start].append(r)

        for slot_start in sorted(slot_buckets.keys()):
            s_riders = slot_buckets[slot_start]
            count = len(s_riders)
            confirmed = count >= min_riders
            runs.append(
                {
                    "run_id": f"{pickup_id}_{slot_start}",
                    "pickup_id": pickup_id,
                    "pickup_label": f"Pickup Zone {cid + 1}",
                    "pickup_lat": c_lat,
                    "pickup_lng": c_lng,
                    "slot_start_min": slot_start,
                    "slot_time": _format_slot(slot_start, slot_minutes),
                    "rider_count": count,
                    "min_riders_required": min_riders,
                    "status": "confirmed" if confirmed else "not enough riders",
                    "recommendation": (
                        "Pooled shuttle confirmed"
                        if confirmed
                        else "Not enough riders for pooled pickup — use Shared Auto, Feeder Bus, or Walk."
                    ),
                    "estimated_cost_per_rider_inr": est_cost,
                    "distance_to_station_km": dist_km,
                    "simulated": True,
                }
            )

    # Also record unclustered (noise) riders as "not enough riders"
    if noise_riders:
        for idx, nr in enumerate(noise_riders, start=1):
            slot_start = (int(nr["departure_minutes"]) // slot_minutes) * slot_minutes
            dist_km = float(nr["distance_to_station_km"])
            runs.append(
                {
                    "run_id": f"{station_id}_UNCLUSTERED_{idx}",
                    "pickup_id": f"{station_id}_ISOLATED_{idx}",
                    "pickup_label": "Isolated Origin (No Nearby Cluster)",
                    "pickup_lat": nr["home_lat"],
                    "pickup_lng": nr["home_lng"],
                    "slot_start_min": slot_start,
                    "slot_time": _format_slot(slot_start, slot_minutes),
                    "rider_count": 1,
                    "min_riders_required": min_riders,
                    "status": "not enough riders",
                    "recommendation": "Not enough riders for pooled pickup — use Shared Auto, Feeder Bus, or Walk.",
                    "estimated_cost_per_rider_inr": _estimate_shuttle_fare(dist_km, fare_cfg),
                    "distance_to_station_km": dist_km,
                    "simulated": True,
                }
            )

    confirmed_runs = [r for r in runs if r["status"] == "confirmed"]
    unconfirmed_runs = [r for r in runs if r["status"] != "confirmed"]

    return {
        "simulated": True,
        "station_id": station_id,
        "station_name": station["name"],
        "time_band": time_band,
        "seed": sim["seed"],
        "min_riders": min_riders,
        "slot_minutes": slot_minutes,
        "pickup_points": pickup_points,
        "runs": sorted(runs, key=lambda r: (-r["rider_count"], r["slot_start_min"])),
        "summary": {
            "total_pickup_zones": len(pickup_points),
            "total_runs": len(runs),
            "confirmed_runs": len(confirmed_runs),
            "not_enough_riders_runs": len(unconfirmed_runs),
            "confirmed_riders": sum(r["rider_count"] for r in confirmed_runs),
            "unconfirmed_riders": sum(r["rider_count"] for r in unconfirmed_runs),
        },
    }


def match_commuter_to_pool(
    station_id: str,
    home_lat: float,
    home_lng: float,
    departure_time: str,
    min_riders: int = 4,
    seed: int = 42,
) -> dict[str, Any]:
    """Assign a commuter registration to the nearest pickup zone and 10-min slot."""
    hh, mm = map(int, departure_time.split(":"))
    dep_min = hh * 60 + mm
    if dep_min < 11 * 60:
        time_band = "morning_peak"
    elif dep_min < 17 * 60:
        time_band = "midday"
    else:
        time_band = "evening_peak"

    pooled = cluster_pooled_pickups(
        station_id=station_id,
        num_riders=300,
        time_band=time_band,
        seed=seed,
        min_riders=min_riders,
    )
    slot_minutes = pooled["slot_minutes"]
    slot_start = (dep_min // slot_minutes) * slot_minutes
    slot_str = _format_slot(slot_start, slot_minutes)

    zones = pooled["pickup_points"]
    if not zones:
        return {
            "simulated": True,
            "station_id": station_id,
            "slot_time": slot_str,
            "status": "not enough riders",
            "recommendation": "Not enough riders for pooled pickup — use Shared Auto, Feeder Bus, or Walk.",
        }

    nearest_zone = min(
        zones, key=lambda z: haversine_km(home_lat, home_lng, z["lat"], z["lng"])
    )
    walk_to_pickup_m = round(
        haversine_km(home_lat, home_lng, nearest_zone["lat"], nearest_zone["lng"]) * 1000
    )

    matching_run = next(
        (
            r for r in pooled["runs"]
            if r["pickup_id"] == nearest_zone["pickup_id"] and r["slot_start_min"] == slot_start
        ),
        None,
    )
    existing_count = matching_run["rider_count"] if matching_run else 0
    new_count = existing_count + 1
    confirmed = new_count >= min_riders

    return {
        "simulated": True,
        "station_id": station_id,
        "station_name": pooled["station_name"],
        "assigned_pickup_id": nearest_zone["pickup_id"],
        "assigned_pickup_label": nearest_zone["label"],
        "pickup_lat": nearest_zone["lat"],
        "pickup_lng": nearest_zone["lng"],
        "walk_to_pickup_m": walk_to_pickup_m,
        "slot_time": slot_str,
        "riders_in_slot_including_you": new_count,
        "min_riders_required": min_riders,
        "status": "confirmed" if confirmed else "not enough riders",
        "recommendation": (
            f"Confirmed! Walk {walk_to_pickup_m}m to {nearest_zone['label']} for the {slot_str} pooled pickup."
            if confirmed
            else f"Not enough riders ({new_count}/{min_riders}) in {slot_str}. Please use Shared Auto, Feeder Bus, or Walk."
        ),
        "estimated_cost_per_rider_inr": nearest_zone["estimated_cost_per_rider_inr"],
    }

