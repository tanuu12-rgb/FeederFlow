"""
Phase 1: Assumption-based feeder demand estimator for Pune Metro stations.

Estimates riders needing a last-mile feeder per station, direction (inbound/outbound),
and time band (morning_peak, midday, evening_peak) using:
    catchment_potential_score * conversion_rate * feeder_share * band_direction_share
All outputs are ranges (low / central / high) and marked simulated/assumption-based.
"""

from __future__ import annotations

from typing import Any

from backend.data_loader import load_assumptions, load_catchments


def _resolve_range(
    base_range: dict[str, float], override_central: float | None
) -> dict[str, float]:
    """Return low/central/high dict, scaling proportionally if override_central is set."""
    if override_central is None:
        return {
            "low": float(base_range["low"]),
            "central": float(base_range["central"]),
            "high": float(base_range["high"]),
        }
    base_c = float(base_range["central"]) or 1e-6
    val = max(0.0, float(override_central))
    return {
        "low": round(val * (float(base_range["low"]) / base_c), 4),
        "central": round(val, 4),
        "high": round(val * (float(base_range["high"]) / base_c), 4),
    }


def estimate_station_demand(
    station_catchment: dict[str, Any],
    assumptions: dict[str, Any],
    conversion_rate: float | None = None,
    feeder_share: float | None = None,
) -> dict[str, Any]:
    """Compute low/central/high feeder demand by time band and direction for one station."""
    dm = assumptions["demand_model"]
    conv = _resolve_range(dm["conversion_rate"], conversion_rate)
    fshare = _resolve_range(dm["feeder_share"], feeder_share)
    score = float(station_catchment["catchment_potential_score"])
    profile = station_catchment.get("land_use_profile", "mixed")

    rows: list[dict[str, Any]] = []
    for band_key, band_cfg in dm["time_bands"].items():
        hours = float(band_cfg["hours"])
        prof_shares = band_cfg["profiles"].get(profile, band_cfg["profiles"]["mixed"])
        for direction in ("inbound", "outbound"):
            dir_share = float(prof_shares[direction])
            low_riders = round(score * conv["low"] * fshare["low"] * dir_share)
            central_riders = round(score * conv["central"] * fshare["central"] * dir_share)
            high_riders = round(score * conv["high"] * fshare["high"] * dir_share)

            rows.append(
                {
                    "station_id": station_catchment["id"],
                    "station_name": station_catchment["name"],
                    "line": station_catchment["line"],
                    "land_use_profile": profile,
                    "time_band": band_key,
                    "time_band_label": band_cfg["label"],
                    "hours": hours,
                    "direction": direction,
                    "riders": {
                        "low": low_riders,
                        "central": central_riders,
                        "high": high_riders,
                    },
                    "riders_per_hour": {
                        "low": round(low_riders / hours, 1),
                        "central": round(central_riders / hours, 1),
                        "high": round(high_riders / hours, 1),
                    },
                    "simulated": True,
                }
            )

    return {
        "station_id": station_catchment["id"],
        "station_name": station_catchment["name"],
        "line": station_catchment["line"],
        "verified": bool(station_catchment.get("verified", False)),
        "land_use_profile": profile,
        "catchment_potential_score": score,
        "simulated": True,
        "assumptions_applied": {
            "conversion_rate": conv,
            "feeder_share": fshare,
        },
        "demand_rows": rows,
    }


def estimate_all_demand(
    conversion_rate: float | None = None,
    feeder_share: float | None = None,
) -> dict[str, Any]:
    """Estimate feeder demand across all stations in data/catchments.json."""
    assumptions = load_assumptions()
    catchments = load_catchments()

    station_results = []
    all_rows = []
    for st in catchments["stations"]:
        res = estimate_station_demand(
            st, assumptions, conversion_rate=conversion_rate, feeder_share=feeder_share
        )
        station_results.append(res)
        all_rows.extend(res["demand_rows"])

    all_rows_sorted = sorted(
        all_rows, key=lambda r: r["riders"]["central"], reverse=True
    )

    return {
        "simulated": True,
        "note": "All demand figures are assumption-based estimates, not measured ridership.",
        "stations": station_results,
        "ranked_segments": all_rows_sorted,
    }

