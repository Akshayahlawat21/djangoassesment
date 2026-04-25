import csv
import json
from pathlib import Path

US_CITIES_CSV = Path(r"C:\Users\aksha\.gemini\antigravity\brain\d564ab1d-7e26-45d5-9377-187f43e20fb7\.system_generated\steps\204\content.md")
FUEL_CSV = Path("fuel-prices-for-be-assessment.csv")
CACHE_PATH = Path("geocoding_cache.json")

def main():
    # 1. Load US Cities Database
    print("Loading US cities database...")
    city_map = {}
    with open(US_CITIES_CSV, newline='', encoding='utf-8') as f:
        # Skip header lines if any (the view_file showed some metadata at top)
        lines = f.readlines()
        csv_start = 0
        for i, line in enumerate(lines):
            if line.startswith("ID,STATE_CODE"):
                csv_start = i
                break
        
        reader = csv.DictReader(lines[csv_start:])
        for row in reader:
            key = f"{row['CITY'].upper()},{row['STATE_CODE'].upper()}"
            city_map[key] = (float(row['LATITUDE']), float(row['LONGITUDE']))
    
    print(f"Loaded {len(city_map)} city coordinates from database.")

    # 2. Identify unique pairs in fuel data
    print("Analyzing fuel prices CSV...")
    fuel_pairs = set()
    with open(FUEL_CSV, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            city = row['City'].strip().upper()
            state = row['State'].strip().upper()
            fuel_pairs.add((city, state))
    
    print(f"Found {len(fuel_pairs)} unique city/state pairs in fuel data.")

    # 3. Match and populate cache
    cache = {}
    if CACHE_PATH.exists():
        with open(CACHE_PATH) as f:
            cache = json.load(f)
    
    matched = 0
    for city, state in fuel_pairs:
        key = f"{city},{state}"
        if key in cache and cache[key] is not None:
            continue
            
        map_key = f"{city},{state}"
        if map_key in city_map:
            cache[key] = city_map[map_key]
            matched += 1
    
    # 4. Save cache
    with open(CACHE_PATH, 'w') as f:
        json.dump(cache, f, indent=2)
    
    print(f"Matched {matched} new pairs from database.")
    print(f"Total cache size: {len(cache)}")
    
    remaining = len(fuel_pairs) - sum(1 for (c, s) in fuel_pairs if f"{c},{s}" in cache and cache[f"{c},{s}"] is not None)
    print(f"Remaining to geocode: {remaining}")

if __name__ == "__main__":
    main()
