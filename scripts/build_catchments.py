"""
Offline catchment builder for FeederFlow Pune.

Uses OSMnx + GeoPandas to:
1. Build 10-minute and 20-minute walking isochrones around each station in stations.json.
2. Count buildings (weighted by footprint area since a population grid is unavailable),
   offices, colleges, and hospitals from OpenStreetMap tags within each ring.
3. Compute a catchment potential score and infer a land-use profile
   (residential_heavy, office_heavy, or mixed).
4. Write static output to data/catchments.json (no runtime OSM calls).
"""

from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import geopandas as gpd
import networkx as nx
import osmnx as ox
from shapely.geometry import Point, mapping
from shapely.ops import unary_union

ROOT_DIR = Path(__file__).resolve().parent.parent
STATIONS_PATH = ROOT_DIR / "stations.json"
ASSUMPTIONS_PATH = ROOT_DIR / "assumptions.json"
OUTPUT_PATH = ROOT_DIR / "data" / "catchments.json"


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def build_isochrone_polygon(
    G_proj: nx.MultiDiGraph,
    center_node: int,
    max_minutes: float,
    walk_speed_m_per_min: float,
):
    """Return a Shapely polygon in G_proj's CRS for the reachable walk subgraph."""
    max_dist_m = max_minutes * walk_speed_m_per_min
    subgraph = nx.ego_graph(G_proj, center_node, radius=max_dist_m, distance="length")

    if len(subgraph.nodes) == 0:
        node_data = G_proj.nodes[center_node]
        return Point(node_data["x"], node_data["y"]).buffer(max_dist_m * 0.5)

    _, edges_gdf = ox.graph_to_gdfs(subgraph, nodes=True, edges=True)
    if edges_gdf is not None and not edges_gdf.empty:
        # Buffer street segments by 55m to form a continuous urban block isochrone
        poly = unary_union(edges_gdf.geometry.buffer(55))
        return poly.simplify(15, preserve_topology=True)

    nodes_gdf = ox.graph_to_gdfs(subgraph, nodes=True, edges=False)
    return unary_union(nodes_gdf.geometry.buffer(65)).simplify(15, preserve_topology=True)


def extract_features_within(
    station_lat: float,
    station_lng: float,
    dist_m: int,
    target_crs: Any,
) -> dict[str, gpd.GeoDataFrame]:
    """Fetch OSM buildings and POIs around station and project to target_crs."""
    tags = {
        "building": True,
        "office": True,
        "amenity": ["college", "university", "hospital", "clinic"],
    }
    gdf = ox.features_from_point((station_lat, station_lng), tags=tags, dist=dist_m)
    if gdf.empty:
        empty = gpd.GeoDataFrame(geometry=[], crs=target_crs)
        return {"buildings": empty, "offices": empty, "colleges": empty, "hospitals": empty}

    gdf = gdf.to_crs(target_crs)

    buildings = (
        gdf[gdf["building"].notna()].copy()
        if "building" in gdf.columns
        else gpd.GeoDataFrame(geometry=[], crs=target_crs)
    )
    offices = (
        gdf[gdf["office"].notna()].copy()
        if "office" in gdf.columns
        else gpd.GeoDataFrame(geometry=[], crs=target_crs)
    )

    if "amenity" in gdf.columns:
        colleges = gdf[gdf["amenity"].isin(["college", "university"])].copy()
        hospitals = gdf[gdf["amenity"].isin(["hospital", "clinic"])].copy()
    else:
        colleges = gpd.GeoDataFrame(geometry=[], crs=target_crs)
        hospitals = gpd.GeoDataFrame(geometry=[], crs=target_crs)

    return {
        "buildings": buildings,
        "offices": offices,
        "colleges": colleges,
        "hospitals": hospitals,
    }


def summarize_ring(features: dict[str, gpd.GeoDataFrame], ring_geom: Any) -> dict[str, Any]:
    """Count buildings, footprint area (sqm), offices, colleges, hospitals inside ring_geom."""
    if ring_geom is None or ring_geom.is_empty:
        return {
            "building_count": 0,
            "building_footprint_sqm": 0.0,
            "office_count": 0,
            "college_count": 0,
            "hospital_count": 0,
        }

    def in_ring(gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
        if gdf.empty:
            return gdf
        centroids = gdf.geometry.centroid
        return gdf[centroids.within(ring_geom)]

    b = in_ring(features["buildings"])
    o = in_ring(features["offices"])
    c = in_ring(features["colleges"])
    h = in_ring(features["hospitals"])

    # Compute footprint area for polygon buildings; fallback 120 sqm for point-only buildings
    footprint_sqm = 0.0
    if not b.empty:
        areas = b.geometry.area
        footprint_sqm = float(sum(a if a > 1.0 else 120.0 for a in areas))

    return {
        "building_count": int(len(b)),
        "building_footprint_sqm": round(footprint_sqm, 1),
        "office_count": int(len(o)),
        "college_count": int(len(c)),
        "hospital_count": int(len(h)),
    }


def compute_ring_score(ring_stats: dict[str, Any], weights: dict[str, float]) -> float:
    return (
        ring_stats["building_footprint_sqm"] * weights["building_footprint_sqm_weight"]
        + ring_stats["office_count"] * weights["office_poi_weight"]
        + ring_stats["college_count"] * weights["college_poi_weight"]
        + ring_stats["hospital_count"] * weights["hospital_poi_weight"]
    )


def infer_land_use_profile(total_stats: dict[str, Any]) -> str:
    """Classify station catchment as residential_heavy, office_heavy, or mixed."""
    non_res_pois = (
        total_stats["office_count"] * 2
        + total_stats["college_count"] * 2
        + total_stats["hospital_count"]
    )
    buildings = max(total_stats["building_count"], 1)
    poi_density = non_res_pois / buildings
    if poi_density >= 0.04 or total_stats["office_count"] >= 25:
        return "office_heavy"
    if poi_density <= 0.015:
        return "residential_heavy"
    return "mixed"


def build_station_catchment(station: dict[str, Any], assumptions: dict[str, Any]) -> dict[str, Any]:
    dm = assumptions["demand_model"]
    walk_speed = float(dm["walking_speed_m_per_min"])
    iso_mins = dm["isochrone_minutes"]  # [10, 20]
    weights = dm["catchment_weights"]

    lat, lng = float(station["lat"]), float(station["lng"])
    max_walk_m = int(max(iso_mins) * walk_speed + 100)

    ox.settings.requests_timeout = 60
    ox.settings.use_cache = True
    ox.settings.overpass_rate_limit = False

    print(f"Building catchment for {station['name']} ({lat}, {lng})...", flush=True)
    G = ox.graph_from_point((lat, lng), dist=max_walk_m, network_type="walk", simplify=True)
    print(f"  -> Downloaded walk graph ({len(G.nodes)} nodes)", flush=True)
    G_proj = ox.project_graph(G)
    target_crs = G_proj.graph["crs"]

    station_pt_wgs = gpd.GeoSeries([Point(lng, lat)], crs="EPSG:4326").to_crs(target_crs).iloc[0]
    center_node = ox.distance.nearest_nodes(G_proj, station_pt_wgs.x, station_pt_wgs.y)

    poly_10_proj = build_isochrone_polygon(G_proj, center_node, iso_mins[0], walk_speed)
    poly_20_proj = build_isochrone_polygon(G_proj, center_node, iso_mins[1], walk_speed)
    ring_10_20_proj = poly_20_proj.difference(poly_10_proj)

    print(f"  -> Fetching OSM buildings & POIs within {max_walk_m}m...", flush=True)
    features = extract_features_within(lat, lng, max_walk_m, target_crs)
    print(f"  -> Fetched {len(features['buildings'])} buildings, {len(features['offices'])} offices", flush=True)

    stats_10 = summarize_ring(features, poly_10_proj)
    stats_10_20 = summarize_ring(features, ring_10_20_proj)

    total_stats = {
        k: round(stats_10[k] + stats_10_20[k], 1) if isinstance(stats_10[k], float) else stats_10[k] + stats_10_20[k]
        for k in stats_10
    }

    score_10 = compute_ring_score(stats_10, weights) * weights["ring_10_min_feeder_factor"]
    score_10_20 = compute_ring_score(stats_10_20, weights) * weights["ring_20_min_feeder_factor"]
    catchment_score = round(score_10 + score_10_20, 1)

    land_use_profile = infer_land_use_profile(total_stats)

    # Convert isochrones to WGS84 GeoJSON for frontend Leaflet rendering
    iso_gdf = gpd.GeoDataFrame(
        {"minutes": [iso_mins[0], iso_mins[1]]},
        geometry=[poly_10_proj, poly_20_proj],
        crs=target_crs,
    ).to_crs("EPSG:4326")

    return {
        "id": station["id"],
        "name": station["name"],
        "line": station["line"],
        "lat": lat,
        "lng": lng,
        "verified": bool(station.get("verified", False)),
        "land_use_profile": land_use_profile,
        "catchment_potential_score": catchment_score,
        "rings": {
            "walk_10_min": stats_10,
            "walk_10_to_20_min": stats_10_20,
            "total_20_min": total_stats,
        },
        "isochrones_geojson": {
            "type": "FeatureCollection",
            "features": [
                {
                    "type": "Feature",
                    "properties": {"minutes": int(row["minutes"]), "station_id": station["id"]},
                    "geometry": mapping(row["geometry"]),
                }
                for _, row in iso_gdf.iterrows()
            ],
        },
    }


def main() -> None:
    stations_data = load_json(STATIONS_PATH)
    assumptions = load_json(ASSUMPTIONS_PATH)

    results = []
    for station in stations_data["stations"]:
        results.append(build_station_catchment(station, assumptions))

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "_comment": "Precomputed offline from OpenStreetMap using OSMnx + GeoPandas. Population grid unavailable: weighted by building footprint area. All demand derived from this is assumption-based/simulated.",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "methodology": "10-min and 20-min walking network isochrones (75 m/min); buildings weighted by footprint area (sqm) + OSM office/college/hospital counts.",
        "stations": results,
    }
    with OUTPUT_PATH.open("w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)

    print(f"Wrote {len(results)} station catchments to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()

