# Geocoding service — Nominatim with persistent file cache
import json
import time
import logging
import requests
from pathlib import Path

logger = logging.getLogger(__name__)

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
HEADERS = {"User-Agent": "FuelRouteOptimizer/1.0 (assessment project)"}


def load_cache(cache_path: Path) -> dict:
    """Load existing geocoding cache from disk."""
    if cache_path.exists():
        with open(cache_path, "r") as f:
            return json.load(f)
    return {}


def save_cache(cache_path: Path, cache: dict) -> None:
    """Persist geocoding cache to disk."""
    with open(cache_path, "w") as f:
        json.dump(cache, f, indent=2)


def geocode_location(query: str, retries: int = 3) -> tuple[float, float] | None:
    """
    Geocode a free-text location string via Nominatim.
    Returns (lat, lon) or None on failure. Uses cache if available.
    """
    from django.conf import settings
    cache_path = getattr(settings, "GEOCODING_CACHE_PATH", None)
    
    query_norm = query.strip().upper()
    cache = {}
    if cache_path:
        cache = load_cache(cache_path)
        if query_norm in cache:
            return cache[query_norm]

    params = {
        "q": query_norm,
        "format": "json",
        "limit": 1,
        "countrycodes": "us",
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
    """
    Geocode a batch of (city, state) pairs.
    Uses a persistent file cache to avoid re-requesting known pairs.
    Returns dict keyed by 'City,State' -> (lat, lon).
    """
    cache = load_cache(cache_path)
    updated = False

    for city, state in city_states:
        key = f"{city.strip().upper()},{state.strip().upper()}"
        if key in cache:
            continue  # Already cached

        query = f"{city.strip().upper()}, {state.strip().upper()}, USA"
        coords = geocode_location(query)

        if coords:
            cache[key] = coords
            logger.info(f"Geocoded: {key} -> {coords}")
        else:
            # Fall back to state capital approximate (mark as None so we skip)
            cache[key] = None
            logger.warning(f"Could not geocode: {key}")

        updated = True
        time.sleep(0.5)  # Nominatim rate limit: max 1 req/sec (be polite)

    if updated:
        save_cache(cache_path, cache)

    return cache
