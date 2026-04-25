# Django Route & Fuel Optimizer API

A high-performance Django REST API that calculates the optimal route between two US cities and identifies the most cost-effective fuel stops based on a provided truck stop dataset.

## 🚀 Quick Start

### 1. Prerequisites
*   Python 3.10+
*   Virtual Environment (provided as `venv`)

### 2. Installation & Startup
```bash
# Activate virtual environment
# Windows:
.\venv\Scripts\activate

# Install dependencies (if not already done)
pip install -r requirements.txt

# Start the server
python manage.py runserver
```

### 3. Test with Postman
**Endpoint:** `POST http://localhost:8000/api/route/`

**Raw JSON Body:**
```json
{
  "start": "New York, NY",
  "finish": "Los Angeles, CA"
}
```

---

## 🏗️ Folder Structure

```text
fuel_route_optimizer/       # Project Configuration
├── settings.py             # App settings & Fuel constraints (MPG, Range)
└── urls.py                 # Main routing table

route_api/                  # Main Application logic
├── services/               # Core logic (The "Service Layer")
│   ├── fuel_data.py        # CSV Parsing & KDTree Spatial Indexing
│   ├── geocoding.py        # Nominatim API wrapper + Persistent Cache
│   ├── routing.py          # OSRM API wrapper (Single-call routing)
│   └── fuel_optimizer.py   # Greedy Look-Ahead Optimization Algorithm
├── serializers.py          # Input validation and Response formatting
├── views.py                # API Endpoint Handlers (Orchestration)
└── apps.py                 # Startup logic (Pre-loads data into memory)

geocoding_cache.json        # Persistent cache for city/station coordinates
fuel-prices.csv             # Raw truck stop dataset
```

---

## 🛠️ Tech Stack & Implementation

### 1. Core Framework
*   **Django & Django Rest Framework (DRF)**: Chosen for robust API structure and clean request/response serialization.

### 2. High-Performance Search
*   **scipy.spatial.KDTree**: Instead of slow SQL queries, we load the ~8,000 truck stops into a KDTree at startup. This allows us to find all gas stations within 10 miles of any route point in **sub-millisecond** time.

### 3. Smart Routing
*   **OSRM (Open Source Routing Machine)**: Used for high-speed routing. The app makes **exactly one call** per request to fetch the full polyline geometry and distance.

### 4. Optimization Algorithm
*   **Greedy Look-Ahead Strategy**: 
    *   The vehicle starts with a 500-mile range.
    *   The algorithm scans ahead to find the cheapest station within reach.
    *   If a cheaper station exists further down the road, it calculates the minimum fuel needed to reach that station, rather than filling up at a more expensive one.
    *   This ensures the total trip cost is minimized while maintaining safety buffers.

### 5. Latency Optimization
*   **Pre-loading**: All data is parsed and indexed when the server starts.
*   **Geocoding Cache**: City coordinates are cached locally to avoid slow network calls to Nominatim during requests.

---

## 🎥 Video Walkthrough (Loom)
When recording your Loom:
1.  Show **Postman** hitting the `/api/route/` endpoint with NYC to LA.
2.  Show the **Health View** at `/api/health/` to demonstrate the data index is ready.
3.  Briefly show `route_api/services/fuel_optimizer.py` to explain the "Look-Ahead" logic.
