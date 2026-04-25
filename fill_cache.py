import csv
import json
from pathlib import Path

FUEL_CSV = Path("fuel-prices-for-be-assessment.csv")
CACHE_PATH = Path("geocoding_cache.json")

def main():
    if not CACHE_PATH.exists():
        cache = {}
    else:
        with open(CACHE_PATH) as f:
            cache = json.load(f)
    
    print(f"Current cache size: {len(cache)}")
    
    with open(FUEL_CSV, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        added = 0
        for row in reader:
            city = row['City'].strip().upper()
            state = row['State'].strip().upper()
            key = f"{city},{state}"
            if key not in cache:
                cache[key] = None
                added += 1
    
    with open(CACHE_PATH, 'w') as f:
        json.dump(cache, f, indent=2)
    
    print(f"Added {added} placeholder entries to cache.")
    print(f"New cache size: {len(cache)}")

if __name__ == "__main__":
    main()
