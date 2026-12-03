"""
Phase 7: Thin Pune Metro basic layer (no real-time claims).

Provides hardcoded Purple Line and Aqua Line station lists, estimated next-train
frequency bands, and a fare calculator from placeholder fare slabs in assumptions.json.
"""

from __future__ import annotations

from typing import Any

from backend.data_loader import load_assumptions, load_catchments


def get_metro_info() -> dict[str, Any]:
    """Return hardcoded two-line station lists, estimated headways, and fare slabs."""
    assumptions = load_assumptions()
    catchments = load_catchments()
    metro_cfg = assumptions["metro_basic"]

    feeder_stations = {s["name"]: s["id"] for s in catchments["stations"]}
    lines_out = []
    for line_name, cfg in metro_cfg["lines"].items():
        stations_detail = [
            {
                "name": st_name,
                "feeder_station_id": feeder_stations.get(st_name),
                "has_feeder_model": st_name in feeder_stations,
            }
            for st_name in cfg["stations"]
        ]
        lines_out.append(
            {
                "line_name": line_name,
                "peak_headway_min": int(cfg["peak_headway_min"]),
                "offpeak_headway_min": int(cfg["offpeak_headway_min"]),
                "estimated_next_train_label": f"Estimated every {cfg['peak_headway_min']} min (peak) / {cfg['offpeak_headway_min']} min (off-peak)",
                "estimated": True,
                "real_time": False,
                "stations": stations_detail,
            }
        )

    return {
        "estimated": True,
        "real_time": False,
        "note": "Schedules and fares are static placeholder estimates. No live train tracking.",
        "lines": lines_out,
        "fare_slabs_inr": metro_cfg["fare_slabs_inr"],
    }


def _station_hops(
    origin: str, destination: str, lines: dict[str, Any]
) -> int:
    """Compute minimum station hops across Purple/Aqua lines (interchange at Civil Court)."""
    if origin == destination:
        return 0

    purple = lines["Purple Line"]["stations"]
    aqua = lines["Aqua Line"]["stations"]

    if origin in purple and destination in purple:
        return abs(purple.index(origin) - purple.index(destination))
    if origin in aqua and destination in aqua:
        return abs(aqua.index(origin) - aqua.index(destination))

    # Interchange at Civil Court
    interchange = "Civil Court"
    if origin in purple and destination in aqua:
        return abs(purple.index(origin) - purple.index(interchange)) + abs(
            aqua.index(interchange) - aqua.index(destination)
        )
    if origin in aqua and destination in purple:
        return abs(aqua.index(origin) - aqua.index(interchange)) + abs(
            purple.index(interchange) - purple.index(destination)
        )

    raise ValueError(f"Unknown station(s): '{origin}' or '{destination}'")


def calculate_metro_fare(origin_station: str, destination_station: str) -> dict[str, Any]:
    """Calculate estimated metro fare from hardcoded fare slabs in assumptions.json."""
    assumptions = load_assumptions()
    metro_cfg = assumptions["metro_basic"]
    hops = _station_hops(origin_station, destination_station, metro_cfg["lines"])

    fare = 0
    if hops > 0:
        for slab in metro_cfg["fare_slabs_inr"]:
            if hops <= int(slab["max_stations"]):
                fare = int(slab["fare"])
                break

    return {
        "origin_station": origin_station,
        "destination_station": destination_station,
        "station_hops": hops,
        "estimated_fare_inr": fare,
        "estimated": True,
        "real_time": False,
    }

