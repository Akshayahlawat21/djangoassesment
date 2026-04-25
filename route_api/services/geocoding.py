
import json
import time
import logging
import requests
from pathlib import Path

logger = logging.getLogger(__name__)

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
HEADERS = {"User-Agent": "FuelRouteOptimizer/1.0 (assessment project)"}


def load_cache(cache_path: Path) -> dict:
    
    if cache_path.exists():
        with open(cache_path, "r") as f:
            return json.load(f)
    return {}


def save_cache(cache_path: Path, cache: dict) -> None:
    
    with open(cache_path, "w") as f:
        json.dump(cache, f, indent=2)


def geocode_location(query: str, retries: int = 3) -> tuple[float, float] | None:
    
    from django.conf import settings
    cache_path = getattr(settings, "GEOCODING_CACHE_PATH", None)
    
    query_norm = query.strip().upper()
    cache = {}
    if cache_path:
        cache = load_cache(cache_path)
        if query_norm in cache:
            return cache[query_norm]

    params = {
        : query_norm,
        : "json",
        : 1,
        : "us",
    }
    for attempt in range(retries):
        try:
            resp = requests.get(NOMINATIM_URL, params=params, headers=HEADERS, timeout=10)
            resp.raise_for_status()
            results = resp.json()
            if results:
                coords = (float(results[0]["lat"]), float(results[0]["lon"]))
                if cache_path:
                    cache[query.upper()] = coords
                    save_cache(cache_path, cache)
                return coords
            return None
        except Exception as e:
            logger.warning(f"Geocoding attempt {attempt+1} failed for '{query}': {e}")
            time.sleep(2)
    return None


def batch_geocode_city_states(
    city_states: list[tuple[str, str]],
    cache_path: Path,
) -> dict[str, tuple[float, float]]:
    
    cache = load_cache(cache_path)
    updated = False

    for city, state in city_states:
        key = f"{city.strip().upper()},{state.strip().upper()}"
        if key in cache:
            continue  

        query = f"{city.strip().upper()}, {state.strip().upper()}, USA"
        coords = geocode_location(query)

        if coords:
            cache[key] = coords
            logger.info(f"Geocoded: {key} -> {coords}")
        else:
            
            cache[key] = None
            logger.warning(f"Could not geocode: {key}")

        updated = True
        time.sleep(0.5)  

    if updated:
        save_cache(cache_path, cache)

    return cache
