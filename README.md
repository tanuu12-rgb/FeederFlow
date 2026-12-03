<<<<<<< HEAD
# FeederFlow Pune

A feeder-demand planning and pooled-pickup system for **Pune Metro** stations, built for the Pune Metro Urban Mobility (last-mile connectivity) hackathon.

> **Important Disclaimer:** There is **no real commuter or ridership data** in this repository. All demand estimates, synthetic riders, pooled pickup schedules, bus allocations, wait ranges, and fare estimates are **simulated or assumption-based**. Every screen displays a visible `"Simulated data"` or `"Estimated"` badge.

---

## Architecture & Stack

- **Backend:** Python 3.11+ / FastAPI (`backend/main.py`)
- **Frontend:** React + Vite (`frontend/`), Leaflet (isochrones & rider cluster map), Recharts (covered vs. uncovered demand chart)
- **Offline Data Pipeline:** OSMnx + GeoPandas (`scripts/build_catchments.py`) — run offline only; zero external API calls at runtime
- **Deploy:** Single multi-stage `Dockerfile` compatible with Google Cloud Run (`PORT` env var)

---

## How Data Was Built (Offline)

`scripts/build_catchments.py` reads station coordinates from [`stations.json`](stations.json) and parameters from [`assumptions.json`](assumptions.json), then:
1. Downloads the OpenStreetMap walking street network around each station (`PCMC`, `Vanaz`, `Swargate`).
2. Builds **10-minute** and **20-minute** walking network isochrones (at `75 m/min`).
3. Counts OSM buildings, offices, colleges/universities, and hospitals/clinics in each ring.
4. **Population weighting:** Because a high-resolution population grid is unavailable, building demand potential is weighted by **OSM building footprint area (sqm)** (`building_footprint_sqm_weight = 0.05`).
5. Infers a station `land_use_profile` (`residential_heavy`, `office_heavy`, or `mixed`) and outputs static GeoJSON + scores to [`data/catchments.json`](data/catchments.json).

---

## What Is Simulated vs. Assumed

### Station Coordinates ([`stations.json`](stations.json))
- Default stations: **PCMC**, **Vanaz**, **Swargate**.
- Every station has `"verified": false` so coordinates can be verified and edited before any real-world use.

### Placeholder Assumptions ([`assumptions.json`](assumptions.json))
Every numerical assumption lives in [`assumptions.json`](assumptions.json) and is marked as an unvalidated placeholder:

| Category | Parameter | Placeholder Value | Notes |
| --- | --- | --- | --- |
| Demand model | Walking speed | `75 m/min` (4.5 km/h) | Used for 10 & 20 min isochrones |
| Demand model | Catchment weights | `0.05/sqm` building, `12` office, `18` college, `10` hospital | 10-min ring feeder factor `0.45`, 10–20 min ring `1.0` |
| Demand model | Conversion rate (low / central / high) | `0.04 / 0.08 / 0.13` | Adjustable via API & UI slider |
| Demand model | Feeder share (low / central / high) | `0.18 / 0.28 / 0.40` | Adjustable via API & UI slider |
| Demand model | Time-band splits | Morning (3h), Midday (6h), Evening (3h) | Residential-heavy peaks inbound AM; office-heavy flips |
| Pooling | Min riders to confirm | `4` riders | Configurable (`min_riders`) |
| Pooling | Departure slot / radius | `10 min` slots / `200 m` DBSCAN radius | Haversine clustering |
| Pooling | Shuttle fare slab | `₹15` base + `₹4/km` (min `₹15`, max `₹35`) | Estimate only |
| Fleet allocation | Bus capacity & load factor | `32` seats, `0.75` load factor | Effective `48` riders/hr/bus at `2.0` trips/hr |
| Fleet allocation | Round-trip time & threshold | `30 min` RTT, `45` riders/hr min bus threshold | Below threshold recommends Shared Auto / Shuttle |
| Commuter modes | Speeds, fares & wait ranges | Walk `4.5 km/h` (`₹0`), Shared Auto `18 km/h` (`4–12 min`), Shuttle `20 km/h` (`3–10 min`), Bus `16 km/h` (`8–20 min`) | All shown as estimates / wait ranges |
| Metro basics | Lines, headways & fare slabs | Purple & Aqua Lines; `7–8 min` peak, `12–15 min` off-peak; `₹10–₹35` | Hardcoded estimates; no live tracking |

### Simulated Outputs
- **Synthetic riders** (`backend/simulate.py`): ~300 seeded riders sampled inside each station's 20-min catchment, each tagged `"simulated": true`.
- **Pooled pickup runs** (`backend/pooling.py`): DBSCAN clusters + 10-min slots marked `"confirmed"` (`>= min_riders`) or `"not enough riders"`.

---

## Limitations

1. **No real ridership or GPS data:** All demand numbers and rider locations are synthetic or assumption-driven.
2. **Unverified station coordinates:** `stations.json` defaults must be verified on the ground.
3. **No live routing or real-time transit feeds:** Distances are straight-line/catchment estimates; train frequencies and wait ranges are static placeholders.
4. **No population grid:** OSM building footprint area is used as a proxy for population/employment density, which depends on OSM mapping completeness in Pune.

---

## Local Setup & Testing

```bash
# 1. Python environment
python -m venv .venv
.venv\Scripts\activate   # or: source .venv/bin/activate
pip install -r requirements.txt

# 2. (Optional) Rebuild catchments offline from OSM
pip install -r requirements-offline.txt
python scripts/build_catchments.py

# 3. Build frontend
cd frontend
npm install
npm run build
cd ..

# 4. Run server & tests
uvicorn backend.main:app --host 0.0.0.0 --port 8000
pytest -v
```

---

## Deploy to Google Cloud Run

```bash
# Set your GCP project & region
export PROJECT_ID="your-gcp-project-id"
export REGION="asia-south1"

# Build & deploy from source using the Dockerfile
gcloud run deploy feederflow-pune \
  --source . \
  --project "$PROJECT_ID" \
  --region "$REGION" \
  --allow-unauthenticated \
  --port 8080
```

Health check endpoint: `GET /health` -> `{"status": "ok"}`.
=======
# FeederFlow
>>>>>>> 3fc3d916515c8c55965918359804dad83438b9ee
