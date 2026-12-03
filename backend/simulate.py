"""
Phase 2: Seeded synthetic rider simulation engine for FeederFlow Pune.

Generates ~300 synthetic riders around a chosen station using its precomputed
20-minute walking catchment polygon in data/catchments.json.
Every rider object carries "simulated": true.
"""

from __future__ import annotations

import math
import random
from typing import Any

from backend.data_loader import load_assumptions, load_catchments

TIME_BAND_WINDOWS_MIN: dict[str, tuple[int, int]] = {
    "morning_peak": (8 * 60, 11 * 60),   # 08:00 - 11:00
    "midday": (11 * 60, 17 * 60),        # 11:00 - 17:00
    "evening_peak": (17 * 60, 20 * 60),  # 17:00 - 20:00
}


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Great-circle distance in kilometers between two WGS84 points."""
    r = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlmb = math.radians(lng2 - lng1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlmb / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _point_in_ring(lng: float, lat: float, ring: list[list[float]]) -> bool:
    """Ray-casting point-in-polygon check for a single linear ring."""
    inside = False
    n = len(ring)
    j = n - 1
    for i in range(n):
        xi, yi = ring[i][0], ring[i][1]
        xj, yj = ring[j][0], ring[j][1]
        if ((yi > lat) != (yj > lat)) and (
            lng < (xj - xi) * (lat - yi) / ((yj - yi) or 1e-12) + xi
        ):
            inside = not inside
        j = i
    return inside


def _point_in_geojson_geom(lng: float, lat: float, geom: dict[str, Any]) -> bool:
    """Check if (lng, lat) lies inside a GeoJSON Polygon or MultiPolygon."""
    gtype = geom.get("type")
    coords = geom.get("coordinates", [])
    if gtype == "Polygon":
        if not coords or not _point_in_ring(lng, lat, coords[0]):
            return False
        for hole in coords[1:]:
            if _point_in_ring(lng, lat, hole):
                return False
        return True
    if gtype == "MultiPolygon":
        for poly in coords:
            if poly and _point_in_ring(lng, lat, poly[0]):
                if not any(_point_in_ring(lng, lat, h) for h in poly[1:]):
                    return True
        return False
    return False


def _geom_bbox(geom: dict[str, Any]) -> tuple[float, float, float, float]:
    """Return (min_lng, min_lat, max_lng, max_lat) for a Polygon or MultiPolygon."""
    pts: list[list[float]] = []
    gtype = geom.get("type")
    coords = geom.get("coordinates", [])
    if gtype == "Polygon":
        for ring in coords:
            pts.extend(ring)
    elif gtype == "MultiPolygon":
        for poly in coords:
            for ring in poly:
                pts.extend(ring)
    lngs = [p[0] for p in pts]
    lats = [p[1] for p in pts]
    return min(lngs), min(lats), max(lngs), max(lats)


def _all_metro_destinations(assumptions: dict[str, Any], exclude_name: str) -> list[str]:
    names: list[str] = []
    for line_cfg in assumptions["metro_basic"]["lines"].values():
        for st in line_cfg["stations"]:
            if st != exclude_name and st not in names:
                names.append(st)
    return names or ["Civil Court"]


def simulate_riders(
    station_id: str = "vanaz",
    num_riders: int = 300,
    time_band: str = "morning_peak",
    seed: int | None = None,
) -> dict[str, Any]:
    """Generate seeded synthetic riders inside the chosen station's catchment."""
    assumptions = load_assumptions()
    catchments = load_catchments()

    station = next(
        (s for s in catchments["stations"] if s["id"] == station_id), None
    )
    if station is None:
        available = [s["id"] for s in catchments["stations"]]
        raise ValueError(f"Unknown station_id '{station_id}'. Available: {available}")

    if time_band not in TIME_BAND_WINDOWS_MIN:
        raise ValueError(
            f"Unknown time_band '{time_band}'. Available: {list(TIME_BAND_WINDOWS_MIN)}"
        )

    if seed is None:
        seed = int(assumptions["pooling"]["default_seed"])
    rng = random.Random(seed)

    # Use 20-minute isochrone polygon for sampling home locations
    features = station["isochrones_geojson"]["features"]
    poly_20 = max(features, key=lambda f: f["properties"]["minutes"])["geometry"]
    min_lng, min_lat, max_lng, max_lat = _geom_bbox(poly_20)

    start_min, end_min = TIME_BAND_WINDOWS_MIN[time_band]
    destinations = _all_metro_destinations(assumptions, station["name"])

    # Create a few realistic neighborhood focal points inside the catchment
    # so riders form natural spatial clusters rather than pure uniform noise.
    anchors: list[tuple[float, float]] = []
    attempts = 0
    while len(anchors) < 8 and attempts < 500:
        attempts += 1
        cand_lng = rng.uniform(min_lng, max_lng)
        cand_lat = rng.uniform(min_lat, max_lat)
        if _point_in_geojson_geom(cand_lng, cand_lat, poly_20):
            anchors.append((cand_lat, cand_lng))

    riders: list[dict[str, Any]] = []
    for idx in range(1, num_riders + 1):
        lat = lng = None
        if anchors and rng.random() < 0.78:
            a_lat, a_lng = rng.choice(anchors)
            for _ in range(25):
                cand_lat = a_lat + rng.gauss(0, 0.0018)
                cand_lng = a_lng + rng.gauss(0, 0.0018)
                if _point_in_geojson_geom(cand_lng, cand_lat, poly_20):
                    lat, lng = cand_lat, cand_lng
                    break

        if lat is None or lng is None:
            for _ in range(100):
                cand_lng = rng.uniform(min_lng, max_lng)
                cand_lat = rng.uniform(min_lat, max_lat)
                if _point_in_geojson_geom(cand_lng, cand_lat, poly_20):
                    lat, lng = cand_lat, cand_lng
                    break

        if lat is None or lng is None:
            lat = float(station["lat"]) + rng.uniform(-0.005, 0.005)
            lng = float(station["lng"]) + rng.uniform(-0.005, 0.005)

        dep_min = rng.randint(start_min, end_min - 1)
        dep_hh = dep_min // 60
        dep_mm = dep_min % 60
        dist_km = round(haversine_km(lat, lng, station["lat"], station["lng"]), 2)

        riders.append(
            {
                "rider_id": f"sim_{station_id}_{idx:03d}",
                "origin_station_id": station["id"],
                "origin_station_name": station["name"],
                "home_lat": round(lat, 6),
                "home_lng": round(lng, 6),
                "distance_to_station_km": dist_km,
                "destination_station": rng.choice(destinations),
                "time_band": time_band,
                "departure_time": f"{dep_hh:02d}:{dep_mm:02d}",
                "departure_minutes": dep_min,
                "simulated": True,
            }
        )

    return {
        "simulated": True,
        "station_id": station["id"],
        "station_name": station["name"],
        "time_band": time_band,
        "seed": seed,
        "count": len(riders),
        "riders": riders,
    }

