"""
One-time geocoding script.
Run this ONCE before starting the server:

    python preload_geocoding.py

It reads the CSV, geocodes all unique (city, state) pairs via Nominatim,
and saves the results to geocoding_cache.json.

Subsequent server starts load from cache instantly (no network calls).
Progress is printed to stdout. Safe to re-run — already-cached entries
are skipped.
"""
import csv
import json
import sys
import time
import requests
from pathlib import Path

CSV_PATH = Path("fuel-prices-for-be-assessment.csv")
CACHE_PATH = Path("geocoding_cache.json")
NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
HEADERS = {"User-Agent": "FuelRouteOptimizer/1.0 (assessment preloader)"}


def load_cache():
    if CACHE_PATH.exists():
        with open(CACHE_PATH) as f:
            return json.load(f)
    return {}


def save_cache(cache):
    with open(CACHE_PATH, "w") as f:
        json.dump(cache, f, indent=2)
    print(f"  Cache saved: {len(cache)} entries -> {CACHE_PATH}")


def geocode(query):
    params = {"q": query, "format": "json", "limit": 1, "countrycodes": "us"}
    for attempt in range(3):
        try:
            r = requests.get(NOMINATIM_URL, params=params, headers=HEADERS, timeout=10)
            r.raise_for_status()
            data = r.json()
            if data:
                return float(data[0]["lat"]), float(data[0]["lon"])
            return None
        except Exception as e:
            print(f"    Retry {attempt+1}: {e}")
            time.sleep(2)
    return None


def main():
    # Collect unique city+state pairs
    unique = set()
    with open(CSV_PATH, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            city = row["City"].strip()
            state = row["State"].strip()
            if city and state:
                unique.add((city, state))

    print(f"Found {len(unique)} unique (city, state) pairs.")

    cache = load_cache()
    already_cached = sum(1 for (c, s) in unique if f"{c.upper()},{s.upper()}" in cache)
    todo = [(c, s) for c, s in unique if f"{c.upper()},{s.upper()}" not in cache]

    print(f"Already cached: {already_cached} | To geocode: {len(todo)}")
    print(f"Estimated time: ~{len(todo) * 0.7:.0f}s ({len(todo)} × 0.7s rate limit)\n")

    sys.stdout.reconfigure(encoding='utf-8')
    for i, (city, state) in enumerate(sorted(todo), 1):
        key = f"{city.upper()},{state.upper()}"
        query = f"{city}, {state}, USA"
        coords = geocode(query)
        cache[key] = coords
        status = f"{coords[0]:.4f},{coords[1]:.4f}" if coords else "NOT FOUND"
        print(f"[{i}/{len(todo)}] {key:40s} -> {status}")
        time.sleep(0.7)  # Nominatim: max 1 req/s

        # Save incrementally every 50 entries (crash-safe)
        if i % 50 == 0:
            save_cache(cache)

    save_cache(cache)
    found = sum(1 for v in cache.values() if v is not None)
    print(f"\nDone! {found}/{len(cache)} pairs successfully geocoded.")


if __name__ == "__main__":
    main()
