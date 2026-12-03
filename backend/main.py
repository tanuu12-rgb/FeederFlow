"""FastAPI application for FeederFlow Pune."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from backend.allocation import allocate_fleet
from backend.commuter import compare_commuter_options, register_pooled_ride
from backend.data_loader import load_assumptions, load_catchments
from backend.demand import estimate_all_demand
from backend.metro import calculate_metro_fare, get_metro_info
from backend.pooling import cluster_pooled_pickups
from backend.simulate import simulate_riders

app = FastAPI(
    title="FeederFlow Pune API",
    description="Assumption-based feeder demand, simulated pooling, and fleet allocation for Pune Metro.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/meta")
def get_meta() -> dict:
    """Return stations, catchments summary, and placeholder assumptions."""
    assumptions = load_assumptions()
    catchments = load_catchments()
    return {
        "simulated": True,
        "assumptions": assumptions,
        "catchments": catchments,
    }


@app.get("/api/demand")
def get_demand(
    conversion_rate: float | None = Query(
        default=None, ge=0.005, le=0.5, description="Override central conversion rate"
    ),
    feeder_share: float | None = Query(
        default=None, ge=0.05, le=0.9, description="Override central feeder share"
    ),
) -> dict:
    """Estimate feeder demand ranges per station, direction, and time band."""
    return estimate_all_demand(
        conversion_rate=conversion_rate,
        feeder_share=feeder_share,
    )


@app.get("/api/simulate")
def get_simulated_riders(
    station_id: str = Query(default="vanaz", description="Station ID (e.g. pcmc, vanaz, swargate)"),
    num_riders: int = Query(default=300, ge=20, le=1000, description="Number of synthetic riders"),
    time_band: str = Query(default="morning_peak", description="morning_peak | midday | evening_peak"),
    seed: int = Query(default=42, description="Random seed for reproducibility"),
) -> dict:
    """Generate seeded synthetic riders inside the station catchment."""
    try:
        return simulate_riders(
            station_id=station_id,
            num_riders=num_riders,
            time_band=time_band,
            seed=seed,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/metro/info")
def metro_info() -> dict:
    """Return hardcoded two-line station lists and estimated frequency bands."""
    return get_metro_info()


@app.get("/api/metro/fare")
def metro_fare(
    origin: str = Query(..., description="Origin station name"),
    destination: str = Query(..., description="Destination station name"),
) -> dict:
    """Calculate estimated metro fare from hardcoded fare slabs."""
    try:
        return calculate_metro_fare(origin, destination)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/allocation")
def get_allocation(
    fleet_size: int = Query(default=12, ge=0, le=100, description="Available feeder buses per time band"),
    conversion_rate: float | None = Query(default=None, ge=0.005, le=0.5),
    feeder_share: float | None = Query(default=None, ge=0.05, le=0.9),
) -> dict:
    """Allocate a limited feeder bus fleet across stations and time bands."""
    return allocate_fleet(
        fleet_size=fleet_size,
        conversion_rate=conversion_rate,
        feeder_share=feeder_share,
    )


class CommuterRegisterRequest(BaseModel):
    station_id: str = "vanaz"
    pickup_id: str | None = None
    home_lat: float | None = None
    home_lng: float | None = None
    departure_time: str = "08:35"
    min_riders: int = 4


@app.get("/api/commuter/options")
def get_commuter_options(
    station_id: str = Query(default="vanaz"),
    pickup_id: str | None = Query(default=None),
    distance_km: float | None = Query(default=None, ge=0.1, le=10.0),
) -> dict:
    """Compare Walk, Shared Auto, Pooled Shuttle, and Feeder Bus estimates."""
    try:
        return compare_commuter_options(
            station_id=station_id,
            pickup_id=pickup_id,
            distance_km=distance_km,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/metro/info")
def metro_info() -> dict:
    """Return hardcoded two-line station lists and estimated frequency bands."""
    return get_metro_info()


@app.get("/api/metro/fare")
def metro_fare(
    origin: str = Query(..., description="Origin station name"),
    destination: str = Query(..., description="Destination station name"),
) -> dict:
    """Calculate estimated metro fare from hardcoded fare slabs."""
    try:
        return calculate_metro_fare(origin, destination)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/commuter/register")
def post_commuter_register(req: CommuterRegisterRequest) -> dict:
    """Register a simulated pooled pickup request and return slot + status."""
    try:
        return register_pooled_ride(
            station_id=req.station_id,
            departure_time=req.departure_time,
            pickup_id=req.pickup_id,
            home_lat=req.home_lat,
            home_lng=req.home_lng,
            min_riders=req.min_riders,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/metro/info")
def metro_info() -> dict:
    """Return hardcoded two-line station lists and estimated frequency bands."""
    return get_metro_info()


@app.get("/api/metro/fare")
def metro_fare(
    origin: str = Query(..., description="Origin station name"),
    destination: str = Query(..., description="Destination station name"),
) -> dict:
    """Calculate estimated metro fare from hardcoded fare slabs."""
    try:
        return calculate_metro_fare(origin, destination)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


FRONTEND_DIST = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if FRONTEND_DIST.exists():
    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/")
    def serve_index() -> FileResponse:
        return FileResponse(str(FRONTEND_DIST / "index.html"))


@app.get("/api/pooling")
def get_pooled_pickups(
    station_id: str = Query(default="vanaz", description="Station ID"),
    num_riders: int = Query(default=300, ge=20, le=1000),
    time_band: str = Query(default="morning_peak"),
    seed: int = Query(default=42),
    min_riders: int = Query(default=4, ge=2, le=20, description="Minimum riders to confirm a pooled run"),
) -> dict:
    """Cluster simulated riders into pickup points and 10-minute departure slots."""
    try:
        return cluster_pooled_pickups(
            station_id=station_id,
            num_riders=num_riders,
            time_band=time_band,
            seed=seed,
            min_riders=min_riders,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/metro/info")
def metro_info() -> dict:
    """Return hardcoded two-line station lists and estimated frequency bands."""
    return get_metro_info()


@app.get("/api/metro/fare")
def metro_fare(
    origin: str = Query(..., description="Origin station name"),
    destination: str = Query(..., description="Destination station name"),
) -> dict:
    """Calculate estimated metro fare from hardcoded fare slabs."""
    try:
        return calculate_metro_fare(origin, destination)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/allocation")
def get_allocation(
    fleet_size: int = Query(default=12, ge=0, le=100, description="Available feeder buses per time band"),
    conversion_rate: float | None = Query(default=None, ge=0.005, le=0.5),
    feeder_share: float | None = Query(default=None, ge=0.05, le=0.9),
) -> dict:
    """Allocate a limited feeder bus fleet across stations and time bands."""
    return allocate_fleet(
        fleet_size=fleet_size,
        conversion_rate=conversion_rate,
        feeder_share=feeder_share,
    )


class CommuterRegisterRequest(BaseModel):
    station_id: str = "vanaz"
    pickup_id: str | None = None
    home_lat: float | None = None
    home_lng: float | None = None
    departure_time: str = "08:35"
    min_riders: int = 4


@app.get("/api/commuter/options")
def get_commuter_options(
    station_id: str = Query(default="vanaz"),
    pickup_id: str | None = Query(default=None),
    distance_km: float | None = Query(default=None, ge=0.1, le=10.0),
) -> dict:
    """Compare Walk, Shared Auto, Pooled Shuttle, and Feeder Bus estimates."""
    try:
        return compare_commuter_options(
            station_id=station_id,
            pickup_id=pickup_id,
            distance_km=distance_km,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/metro/info")
def metro_info() -> dict:
    """Return hardcoded two-line station lists and estimated frequency bands."""
    return get_metro_info()


@app.get("/api/metro/fare")
def metro_fare(
    origin: str = Query(..., description="Origin station name"),
    destination: str = Query(..., description="Destination station name"),
) -> dict:
    """Calculate estimated metro fare from hardcoded fare slabs."""
    try:
        return calculate_metro_fare(origin, destination)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/commuter/register")
def post_commuter_register(req: CommuterRegisterRequest) -> dict:
    """Register a simulated pooled pickup request and return slot + status."""
    try:
        return register_pooled_ride(
            station_id=req.station_id,
            departure_time=req.departure_time,
            pickup_id=req.pickup_id,
            home_lat=req.home_lat,
            home_lng=req.home_lng,
            min_riders=req.min_riders,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/metro/info")
def metro_info() -> dict:
    """Return hardcoded two-line station lists and estimated frequency bands."""
    return get_metro_info()


@app.get("/api/metro/fare")
def metro_fare(
    origin: str = Query(..., description="Origin station name"),
    destination: str = Query(..., description="Destination station name"),
) -> dict:
    """Calculate estimated metro fare from hardcoded fare slabs."""
    try:
        return calculate_metro_fare(origin, destination)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


FRONTEND_DIST = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if FRONTEND_DIST.exists():
    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/")
    def serve_index() -> FileResponse:
        return FileResponse(str(FRONTEND_DIST / "index.html"))

