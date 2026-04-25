import json
from pathlib import Path

def debug():
    p = Path('geocoding_cache.json')
    if not p.exists():
        print("Cache file not found!")
        return
    
    with open(p) as f:
        cache = json.load(f)
    
    target = "NEW YORK, NY"
    print(f"Checking for exactly '{target}': {target in cache}")
    if target in cache:
        print(f"Value: {cache[target]}")
    
    print("\nSimilar keys:")
    for k in cache.keys():
        if "NEW YORK" in k.upper():
            print(f"  '{k}' -> {cache[k]}")

if __name__ == "__main__":
    debug()
