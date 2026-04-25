import json
from pathlib import Path

def final_seed():
    p = Path('geocoding_cache.json')
    if p.exists():
        with open(p) as f:
            cache = json.load(f)
    else:
        cache = {}
    
    # Major cities and test cases
    seeds = {
        "NEW YORK, NY": [40.7128, -74.0060],
        "WASHINGTON, DC": [38.8951, -77.0364],
        "LOS ANGELES, CA": [34.0522, -118.2437],
        "CHICAGO, IL": [41.8781, -87.6298],
        "HOUSTON, TX": [29.7604, -95.3698],
        "PHOENIX, AZ": [33.4484, -112.0740],
        "PHILADELPHIA, PA": [39.9526, -75.1652],
        "SAN ANTONIO, TX": [29.4241, -98.4936],
        "SAN DIEGO, CA": [32.7157, -117.1611],
        "DALLAS, TX": [32.7767, -96.7970],
        "SAN JOSE, CA": [37.3382, -121.8863],
        "AUSTIN, TX": [30.2672, -97.7431],
        "ATLANTA, GA": [33.7490, -84.3880],
        "MIAMI, FL": [25.7617, -80.1918],
    }
    
    for k, v in seeds.items():
        cache[k] = v
        # Also add no-space variant
        cache[k.replace(", ", ",")] = v
    
    with open(p, 'w') as f:
        json.dump(cache, f, indent=2)
    print(f"Successfully seeded {len(seeds)} major cities into the cache.")

if __name__ == "__main__":
    final_seed()
