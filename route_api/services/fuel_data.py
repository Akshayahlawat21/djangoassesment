"""
Fuel data loader — reads the CSV, geocodes unique city+state pairs,
and builds a scipy KDTree for fast nearest-neighbour lookups.

Loaded once at application startup via route_api/apps.py.
"""
import csv
import logging
import math
from pathlib import Path

import numpy as np
from scipy.spatial import KDTree

from .geocoding import batch_geocode_city_states

logger = logging.getLogger(__name__)

# Module-level singletons (populated in load_fuel_data)
FUEL_STATIONS: list[dict] = []
FUEL_KDTREE: KDTree | None = None
STATION_COORDS: np.ndarray | None = None  # shape (N, 2) — [lat, lon]


def _parse_csv(csv_path: Path) -> list[dict]:
    """
    Read CSV, deduplicate by station ID, average retail price per station.
    Returns list of station dicts with keys:
        id, name, address, city, state, price
    """
    aggregated: dict[int, dict] = {}

    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                station_id = int(row["OPIS Truckstop ID"])
                price = float(row["Retail Price"])
            except (ValueError, KeyError):
                continue

            if station_id not in aggregated:
                aggregated[station_id] = {
                    "id": station_id,
                    "name": row["Truckstop Name"].strip(),
                    "address": row["Address"].strip(),
                    "city": row["City"].strip(),
                    "state": row["State"].strip(),
                    "prices": [],
                }
            aggregated[station_id]["prices"].append(price)

    # Compute average price, drop the raw list
    stations = []
    for s in aggregated.values():
        s["price"] = round(sum(s["prices"]) / len(s["prices"]), 4)
        del s["prices"]
        stations.append(s)

    logger.info(f"Parsed {len(stations)} unique stations from CSV.")
    return stations


def load_fuel_data(csv_path: Path, cache_path: Path) -> None:
    """
    Main entry point called at startup.
    1. Parse CSV
    2. Geocode unique (city, state) pairs
    3. Attach lat/lon to each station
    4. Build KDTree
    """
    global FUEL_STATIONS, FUEL_KDTREE, STATION_COORDS

    stations = _parse_csv(csv_path)

    # Collect unique (city, state) pairs
    # unique_city_states = list({(s["city"], s["state"]) for s in stations})
    # logger.info(f"Geocoding {len(unique_city_states)} unique city/state pairs…")
    # coord_cache = batch_geocode_city_states(unique_city_states, cache_path)

    # Use whatever is in the cache file right now
    from .geocoding import load_cache
    coord_cache = load_cache(cache_path)

    # Attach coordinates, drop stations with unknown locations
    geo_stations = []
    for s in stations:
        key = f"{s['city'].upper()},{s['state'].upper()}"
        coords = coord_cache.get(key)
        if coords is None:
            continue
        s["lat"], s["lon"] = coords
        geo_stations.append(s)

    logger.info(f"{len(geo_stations)} stations with valid coordinates.")

    FUEL_STATIONS = geo_stations
    STATION_COORDS = np.array([[s["lat"], s["lon"]] for s in geo_stations])
    FUEL_KDTREE = KDTree(STATION_COORDS)

    logger.info("KDTree built. Fuel data ready.")


def get_stations_near_point(
    lat: float, lon: float, radius_miles: float
) -> list[dict]:
    """
    Return all stations within radius_miles of (lat, lon).
    Uses approximate degree-to-mile conversion (1° ≈ 69 miles).
    """
    if FUEL_KDTREE is None:
        raise RuntimeError("Fuel data not loaded. Call load_fuel_data() first.")

    radius_deg = radius_miles / 69.0
    indices = FUEL_KDTREE.query_ball_point([lat, lon], radius_deg)

    results = []
    for i in indices:
        station = dict(FUEL_STATIONS[i])
        slat, slon = STATION_COORDS[i]
        station["distance_miles"] = _haversine(lat, lon, slat, slon)
        results.append(station)

    return results


def _haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in miles between two lat/lon points."""
    R = 3958.8  # Earth radius in miles
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
