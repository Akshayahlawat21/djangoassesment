"""
OSRM routing service.

Makes exactly ONE API call to fetch the route between two coordinates.
Returns the decoded route geometry and total distance in miles.
"""
import logging
import math

import requests
from django.conf import settings

logger = logging.getLogger(__name__)


def get_route(
    start_lat: float, start_lon: float,
    end_lat: float, end_lon: float,
) -> dict:
    """
    Call OSRM once to get the driving route.

    Returns:
        {
            "coordinates": [[lat, lon], ...],   # decoded geometry
            "distance_miles": float,
            "duration_seconds": float,
        }

    Raises:
        ValueError: if OSRM returns no route.
    """
    base_url = getattr(settings, "OSRM_BASE_URL", "http://router.project-osrm.org")
    url = (
        f"{base_url}/route/v1/driving/"
        f"{start_lon},{start_lat};{end_lon},{end_lat}"
    )
    params = {
        "overview": "full",
        "geometries": "geojson",   # returns [lon, lat] arrays
        "steps": "false",
    }

    logger.info(f"Calling OSRM: {url}")
    try:
        resp = requests.get(url, params=params, timeout=30)
        resp.raise_for_status()
        data = resp.json()
    except requests.RequestException as e:
        raise ValueError(f"OSRM request failed: {e}") from e

    if data.get("code") != "Ok" or not data.get("routes"):
        raise ValueError(f"OSRM returned no route. Response: {data.get('code')}")

    route = data["routes"][0]
    # GeoJSON coordinates are [lon, lat] — flip to [lat, lon]
    coords = [
        [pt[1], pt[0]]
        for pt in route["geometry"]["coordinates"]
    ]

    distance_meters = route["legs"][0]["distance"]
    distance_miles = distance_meters / 1609.344

    duration_seconds = route["legs"][0]["duration"]

    return {
        "coordinates": coords,
        "distance_miles": round(distance_miles, 2),
        "duration_seconds": round(duration_seconds, 0),
    }


def compute_cumulative_distances(coords: list[list[float]]) -> list[float]:
    """
    Compute cumulative arc-length distances (in miles) for each
    coordinate in the route polyline.

    Returns a list of the same length as coords, where index i
    holds the total miles from coords[0] to coords[i].
    """
    cumulative = [0.0]
    for i in range(1, len(coords)):
        lat1, lon1 = coords[i - 1]
        lat2, lon2 = coords[i]
        cumulative.append(cumulative[-1] + _haversine(lat1, lon1, lat2, lon2))
    return cumulative


def sample_route(
    coords: list[list[float]],
    cumulative: list[float],
    interval_miles: float,
) -> list[dict]:
    """
    Sample waypoints along the route at every `interval_miles`.

    Returns list of:
        {"lat": float, "lon": float, "mile_marker": float}
    """
    if not coords:
        return []

    total_distance = cumulative[-1]
    samples = []
    next_target = 0.0

    for i, (lat, lon) in enumerate(coords):
        current_mile = cumulative[i]
        while next_target <= current_mile and next_target <= total_distance:
            # Linear interpolation if between two points
            if i == 0 or cumulative[i - 1] >= next_target:
                slat, slon = lat, lon
            else:
                seg_start_mile = cumulative[i - 1]
                seg_end_mile = cumulative[i]
                seg_frac = (next_target - seg_start_mile) / (seg_end_mile - seg_start_mile)
                prev_lat, prev_lon = coords[i - 1]
                slat = prev_lat + seg_frac * (lat - prev_lat)
                slon = prev_lon + seg_frac * (lon - prev_lon)

            samples.append({"lat": slat, "lon": slon, "mile_marker": round(next_target, 2)})
            next_target += interval_miles

    return samples


def _haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in miles."""
    R = 3958.8
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
