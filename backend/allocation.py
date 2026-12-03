"""
Phase 4: Feeder bus fleet allocation engine for FeederFlow Pune.

Computes buses needed per station and time band:
    buses_needed = riders_per_hour / (seats * load_factor * trips_per_bus_per_hour)
Allocates a limited fleet greedily per time band to maximize covered demand.
Where corridor demand is below min_bus_corridor_demand_per_hr, recommends
Shared Auto or Pooled Shuttle instead of a full feeder bus.
All demand and coverage figures are returned as low/central/high ranges.
"""

from __future__ import annotations

from typing import Any

from backend.data_loader import load_assumptions
from backend.demand import estimate_all_demand


def allocate_fleet(
    fleet_size: int | None = None,
    conversion_rate: float | None = None,
    feeder_share: float | None = None,
) -> dict[str, Any]:
    """Greedily allocate a limited bus fleet across stations and time bands."""
    assumptions = load_assumptions()
    alloc_cfg = assumptions["fleet_allocation"]

    if fleet_size is None:
        fleet_size = int(alloc_cfg["default_fleet_size"])

    seats = float(alloc_cfg["bus_capacity_seats"])
    load_factor = float(alloc_cfg["load_factor"])
    rtt_min = float(alloc_cfg["round_trip_time_min"])
    trips_per_hr = float(alloc_cfg["trips_per_bus_per_hour"])
    min_bus_demand = float(alloc_cfg["min_bus_corridor_demand_per_hr"])

    bus_cap_per_hr = seats * load_factor * trips_per_hr

    demand_data = estimate_all_demand(
        conversion_rate=conversion_rate,
        feeder_share=feeder_share,
    )

    # Group by (station_id, time_band): binding loop capacity is max(inbound, outbound) per hour
    grouped: dict[tuple[str, str], dict[str, Any]] = {}
    for row in demand_data["ranked_segments"]:
        key = (row["station_id"], row["time_band"])
        if key not in grouped:
            grouped[key] = {
                "station_id": row["station_id"],
                "station_name": row["station_name"],
                "line": row["line"],
                "land_use_profile": row["land_use_profile"],
                "time_band": row["time_band"],
                "time_band_label": row["time_band_label"],
                "hours": row["hours"],
                "dominant_direction": row["direction"],
                "demand_per_hr": dict(row["riders_per_hour"]),
            }
        else:
            existing = grouped[key]
            if row["riders_per_hour"]["central"] > existing["demand_per_hr"]["central"]:
                existing["dominant_direction"] = row["direction"]
                existing["demand_per_hr"] = dict(row["riders_per_hour"])

    # Organize by time_band for greedy fleet allocation (fleet can be deployed in each band)
    bands_order = list(assumptions["demand_model"]["time_bands"].keys())
    allocations: list[dict[str, Any]] = []

    for band in bands_order:
        band_items = [v for (sid, tb), v in grouped.items() if tb == band]
        for item in band_items:
            item["buses_allocated"] = 0
            c_dem = item["demand_per_hr"]["central"]
            item["below_bus_threshold"] = c_dem < min_bus_demand
            item["recommended_mode"] = (
                "Shared Auto / Pooled Shuttle" if item["below_bus_threshold"] else "Feeder Bus"
            )

        remaining = int(fleet_size)
        while remaining > 0:
            best_item = None
            best_gain = 0.0
            for item in band_items:
                if item["below_bus_threshold"]:
                    continue
                already_cap = item["buses_allocated"] * bus_cap_per_hr
                uncovered = max(0.0, item["demand_per_hr"]["central"] - already_cap)
                gain = min(bus_cap_per_hr, uncovered)
                if gain > best_gain:
                    best_gain = gain
                    best_item = item
            if best_item is None or best_gain <= 0.0:
                break
            best_item["buses_allocated"] += 1
            remaining -= 1

        for item in band_items:
            buses = item["buses_allocated"]
            cap = buses * bus_cap_per_hr
            d = item["demand_per_hr"]
            hrs = float(item["hours"])

            covered_hr = {
                t: round(min(d[t], cap), 1) for t in ("low", "central", "high")
            }
            uncovered_hr = {
                t: round(max(0.0, d[t] - cap), 1) for t in ("low", "central", "high")
            }
            covered_band = {
                t: round(covered_hr[t] * hrs) for t in ("low", "central", "high")
            }
            uncovered_band = {
                t: round(uncovered_hr[t] * hrs) for t in ("low", "central", "high")
            }
            buses_needed = {
                t: round(d[t] / bus_cap_per_hr, 1) for t in ("low", "central", "high")
            }
            headway_min = round(rtt_min / buses, 1) if buses > 0 else None

            allocations.append(
                {
                    "station_id": item["station_id"],
                    "station_name": item["station_name"],
                    "line": item["line"],
                    "land_use_profile": item["land_use_profile"],
                    "time_band": item["time_band"],
                    "time_band_label": item["time_band_label"],
                    "hours": hrs,
                    "dominant_direction": item["dominant_direction"],
                    "buses_allocated": buses,
                    "buses_needed_range": buses_needed,
                    "headway_min": headway_min,
                    "recommended_mode": item["recommended_mode"],
                    "below_bus_threshold": item["below_bus_threshold"],
                    "demand_per_hr": d,
                    "covered_per_hr": covered_hr,
                    "uncovered_per_hr": uncovered_hr,
                    "covered_band_riders": covered_band,
                    "uncovered_band_riders": uncovered_band,
                    "simulated": True,
                }
            )

    total_covered = {
        t: sum(a["covered_band_riders"][t] for a in allocations)
        for t in ("low", "central", "high")
    }
    total_uncovered = {
        t: sum(a["uncovered_band_riders"][t] for a in allocations)
        for t in ("low", "central", "high")
    }

    return {
        "simulated": True,
        "fleet_size": fleet_size,
        "bus_effective_capacity_per_hr": bus_cap_per_hr,
        "min_bus_corridor_demand_per_hr": min_bus_demand,
        "totals": {
            "covered_band_riders": total_covered,
            "uncovered_band_riders": total_uncovered,
        },
        "allocations": sorted(
            allocations, key=lambda a: a["uncovered_band_riders"]["central"], reverse=True
        ),
    }

