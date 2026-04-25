"""
Fuel Route API Views.

POST /api/route/
    Body: { "start": "...", "finish": "..." }
    Returns route geometry, optimal fuel stops, and cost summary.

GET /api/health/
    Returns service health and data-load status.
"""
import logging
import time

from django.conf import settings
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import RouteRequestSerializer
from .services import fuel_data as fd
from .services.geocoding import geocode_location
from .services.routing import (
    compute_cumulative_distances,
    get_route,
    sample_route,
)
from .services.fuel_optimizer import (
    build_stations_on_route,
    calculate_summary,
    optimize_fuel_stops,
)

logger = logging.getLogger(__name__)


class RouteView(APIView):
    """
    POST /api/route/

    Accepts start and finish location strings, returns an optimized
    fuel-stop plan with route geometry and total cost.
    """

    def post(self, request):
        t_start = time.perf_counter()

        # ── 1. Validate input ─────────────────────────────────────────────────
        serializer = RouteRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        start_name = serializer.validated_data["start"]
        finish_name = serializer.validated_data["finish"]

        # ── 2. Geocode start & finish ─────────────────────────────────────────
        start_coords = geocode_location(start_name)
        if not start_coords:
            return Response(
                {"error": f"Could not geocode start location: '{start_name}'"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        finish_coords = geocode_location(finish_name)
        if not finish_coords:
            return Response(
                {"error": f"Could not geocode finish location: '{finish_name}'"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        start_lat, start_lon = start_coords
        finish_lat, finish_lon = finish_coords

        # ── 3. Get route from OSRM (single API call) ──────────────────────────
        try:
            route_data = get_route(start_lat, start_lon, finish_lat, finish_lon)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_502_BAD_GATEWAY)

        coords = route_data["coordinates"]
        total_distance = route_data["distance_miles"]

        # ── 4. Sample route + find stations ───────────────────────────────────
        cumulative = compute_cumulative_distances(coords)
        interval = getattr(settings, "ROUTE_SAMPLE_INTERVAL_MILES", 30)
        waypoints = sample_route(coords, cumulative, interval_miles=interval)

        stations_on_route = build_stations_on_route(waypoints, total_distance)

        # ── 5. Optimize fuel stops ─────────────────────────────────────────────
        try:
            fuel_stops = optimize_fuel_stops(stations_on_route, total_distance)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_422_UNPROCESSABLE_ENTITY)

        # ── 6. Build response ──────────────────────────────────────────────────
        summary = calculate_summary(fuel_stops, total_distance)

        fuel_stops_data = [
            {
                "name": fs.station.name,
                "address": fs.station.address,
                "city": fs.station.city,
                "state": fs.station.state,
                "lat": fs.station.lat,
                "lon": fs.station.lon,
                "price_per_gallon": fs.station.price,
                "gallons_purchased": fs.gallons_purchased,
                "cost_usd": fs.cost,
                "mile_marker": fs.station.mile_marker,
                "off_route_miles": fs.station.off_route_miles,
                "fuel_level_before_miles": fs.fuel_level_before,
                "fuel_level_after_miles": fs.fuel_level_after,
            }
            for fs in fuel_stops
        ]

        elapsed = round((time.perf_counter() - t_start) * 1000, 1)
        logger.info(f"Route computed in {elapsed}ms | stops={len(fuel_stops)}")

        response_data = {
            "start": start_name,
            "finish": finish_name,
            "route_geometry": coords,
            "fuel_stops": fuel_stops_data,
            "summary": summary,
            "_meta": {
                "computation_time_ms": elapsed,
                "route_distance_miles": total_distance,
                "route_duration_seconds": route_data["duration_seconds"],
            },
        }

        return Response(response_data, status=status.HTTP_200_OK)


class HealthView(APIView):
    """
    GET /api/health/

    Returns service status and fuel data load information.
    Useful for Postman / deployment verification.
    """

    def get(self, request):
        stations_loaded = len(fd.FUEL_STATIONS)
        kdtree_ready = fd.FUEL_KDTREE is not None

        return Response({
            "status": "ok" if kdtree_ready else "degraded",
            "fuel_stations_loaded": stations_loaded,
            "kdtree_ready": kdtree_ready,
            "vehicle_range_miles": getattr(settings, "VEHICLE_RANGE_MILES", 500),
            "vehicle_mpg": getattr(settings, "VEHICLE_MPG", 10),
            "max_off_route_miles": getattr(settings, "MAX_OFF_ROUTE_MILES", 10),
        })
