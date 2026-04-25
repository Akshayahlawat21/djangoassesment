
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
    

    def post(self, request):
        t_start = time.perf_counter()

        
        serializer = RouteRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        start_name = serializer.validated_data["start"]
        finish_name = serializer.validated_data["finish"]

        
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

        
        try:
            route_data = get_route(start_lat, start_lon, finish_lat, finish_lon)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_502_BAD_GATEWAY)

        coords = route_data["coordinates"]
        total_distance = route_data["distance_miles"]

        
        cumulative = compute_cumulative_distances(coords)
        interval = getattr(settings, "ROUTE_SAMPLE_INTERVAL_MILES", 30)
        waypoints = sample_route(coords, cumulative, interval_miles=interval)

        stations_on_route = build_stations_on_route(waypoints, total_distance)

        
        try:
            fuel_stops = optimize_fuel_stops(stations_on_route, total_distance)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_422_UNPROCESSABLE_ENTITY)

        
        summary = calculate_summary(fuel_stops, total_distance)

        fuel_stops_data = [
            {
                : fs.station.name,
                : fs.station.address,
                : fs.station.city,
                : fs.station.state,
                : fs.station.lat,
                : fs.station.lon,
                : fs.station.price,
                : fs.gallons_purchased,
                : fs.cost,
                : fs.station.mile_marker,
                : fs.station.off_route_miles,
                : fs.fuel_level_before,
                : fs.fuel_level_after,
            }
            for fs in fuel_stops
        ]

        elapsed = round((time.perf_counter() - t_start) * 1000, 1)
        logger.info(f"Route computed in {elapsed}ms | stops={len(fuel_stops)}")

        response_data = {
            : start_name,
            : finish_name,
            : coords,
            : fuel_stops_data,
            : summary,
            : {
                : elapsed,
                : total_distance,
                : route_data["duration_seconds"],
            },
        }

        return Response(response_data, status=status.HTTP_200_OK)


class HealthView(APIView):
    

    def get(self, request):
        stations_loaded = len(fd.FUEL_STATIONS)
        kdtree_ready = fd.FUEL_KDTREE is not None

        return Response({
            : "ok" if kdtree_ready else "degraded",
            : stations_loaded,
            : kdtree_ready,
            : getattr(settings, "VEHICLE_RANGE_MILES", 500),
            : getattr(settings, "VEHICLE_MPG", 10),
            : getattr(settings, "MAX_OFF_ROUTE_MILES", 10),
        })
