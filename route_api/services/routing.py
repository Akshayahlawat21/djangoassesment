
import logging
import math

import requests
from django.conf import settings

logger = logging.getLogger(__name__)


def get_route(
    start_lat: float, start_lon: float,
    end_lat: float, end_lon: float,
) -> dict:
    
    base_url = getattr(settings, "OSRM_BASE_URL", "http://router.project-osrm.org")
    url = (
        
        
    )
    params = {
        : "full",
        : "geojson",   
        : "false",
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
    
    coords = [
        [pt[1], pt[0]]
        for pt in route["geometry"]["coordinates"]
    ]

    distance_meters = route["legs"][0]["distance"]
    distance_miles = distance_meters / 1609.344

    duration_seconds = route["legs"][0]["duration"]

    return {
        : coords,
        : round(distance_miles, 2),
        : round(duration_seconds, 0),
    }


def compute_cumulative_distances(coords: list[list[float]]) -> list[float]:
    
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
    
    if not coords:
        return []

    total_distance = cumulative[-1]
    samples = []
    next_target = 0.0

    for i, (lat, lon) in enumerate(coords):
        current_mile = cumulative[i]
        while next_target <= current_mile and next_target <= total_distance:
            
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
    
    R = 3958.8
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
