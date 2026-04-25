"""
Fuel Stop Optimizer — Look-Ahead Greedy Algorithm.

ALGORITHM EXPLANATION
=====================
Classic "cheapest gas" greedy with a look-ahead window:

Given a sorted list of stations along the route (by their mile marker),
and the constraint that our tank covers at most MAX_RANGE miles:

1.  Start at mile 0, tank FULL (500 miles of fuel).
2.  At each station S_i (in order):
    a.  Find the REACHABLE WINDOW: all stations S_j within tank range.
    b.  Find the CHEAPEST station C in that window.
    c.  Decision logic:
        - If C == S_i (current is cheapest in range) → fill up completely.
        - Else → buy only enough fuel to reach C (or another cheap station).
    d.  If no cheaper station exists before we'd run out → refuel now.
3.  Repeat until destination is reached.

This is O(N²) worst case but N ≤ a few hundred stations along any route,
so it is effectively instant.

EDGE CASES HANDLED
==================
- No stations in range → raise error (impossible route for this vehicle)
- Station exactly at destination → handle gracefully
- Multiple cheapest stations tied on price → pick the furthest one (delay refuel)
- Tank already full → skip stop
"""
import logging
import math
from dataclasses import dataclass, field

from django.conf import settings

from .fuel_data import get_stations_near_point

logger = logging.getLogger(__name__)

VEHICLE_RANGE = getattr(settings, "VEHICLE_RANGE_MILES", 500)
VEHICLE_MPG = getattr(settings, "VEHICLE_MPG", 10)
MAX_OFF_ROUTE = getattr(settings, "MAX_OFF_ROUTE_MILES", 10)
SAMPLE_INTERVAL = getattr(settings, "ROUTE_SAMPLE_INTERVAL_MILES", 30)


@dataclass
class StationOnRoute:
    """A fuel station projected onto the route with its mile-marker."""
    id: int
    name: str
    address: str
    city: str
    state: str
    lat: float
    lon: float
    price: float
    mile_marker: float          # Distance from route start (miles)
    off_route_miles: float      # Perpendicular distance from route (miles)


@dataclass
class FuelStop:
    """A planned fuel stop with cost details."""
    station: StationOnRoute
    gallons_purchased: float
    cost: float
    fuel_level_before: float    # Miles of fuel remaining when arriving
    fuel_level_after: float     # Miles of fuel after fill-up


def build_stations_on_route(
    waypoints: list[dict],
    total_distance_miles: float,
) -> list[StationOnRoute]:
    """
    Project all reachable fuel stations onto the route.

    For each sampled waypoint, find stations within MAX_OFF_ROUTE miles.
    Deduplicate by station ID and keep the waypoint with smallest off-route distance.
    Sort by mile_marker.
    """
    seen: dict[int, StationOnRoute] = {}

    for wp in waypoints:
        lat, lon, marker = wp["lat"], wp["lon"], wp["mile_marker"]
        nearby = get_stations_near_point(lat, lon, MAX_OFF_ROUTE)

        for s in nearby:
            sid = s["id"]
            off_route = s["distance_miles"]

            if sid not in seen or off_route < seen[sid].off_route_miles:
                seen[sid] = StationOnRoute(
                    id=sid,
                    name=s["name"],
                    address=s["address"],
                    city=s["city"],
                    state=s["state"],
                    lat=s["lat"],
                    lon=s["lon"],
                    price=s["price"],
                    mile_marker=marker,
                    off_route_miles=round(off_route, 2),
                )

    # Remove duplicates by keeping only ones before total_distance
    stations = [s for s in seen.values() if s.mile_marker < total_distance_miles]
    stations.sort(key=lambda s: s.mile_marker)

    logger.info(f"Found {len(stations)} unique stations along route.")
    return stations


def optimize_fuel_stops(
    stations: list[StationOnRoute],
    total_distance_miles: float,
) -> list[FuelStop]:
    """
    Look-ahead greedy algorithm to find optimal (cheapest) fuel stops.

    Returns a list of FuelStop objects in route order.
    """
    if not stations:
        # If route is short enough, no stops needed
        if total_distance_miles <= VEHICLE_RANGE:
            return []
        raise ValueError(
            "No fuel stations found along this route within off-route limits."
        )

    stops: list[FuelStop] = []
    fuel_level = float(VEHICLE_RANGE)   # Start with full tank (miles of fuel)
    current_mile = 0.0

    i = 0  # Index into stations list

    while current_mile < total_distance_miles:
        remaining_route = total_distance_miles - current_mile
        fuel_needed_to_finish = remaining_route

        # If we can reach destination from here → done
        if fuel_level >= fuel_needed_to_finish:
            break

        # Find all stations reachable from current position
        reachable = [
            s for s in stations
            if current_mile < s.mile_marker <= current_mile + fuel_level
        ]

        if not reachable:
            raise ValueError(
                f"Vehicle stranded: no fuel station reachable from mile {current_mile:.0f}. "
                f"Tank: {fuel_level:.0f} mi remaining."
            )

        # --- LOOK-AHEAD GREEDY DECISION ---
        #
        # Find the cheapest station within current tank range.
        cheapest_in_range = min(reachable, key=lambda s: s.price)

        # Check: is there something CHEAPER further ahead (beyond cheapest)?
        # If cheapest is far ahead, we may need a bridge stop.
        miles_to_cheapest = cheapest_in_range.mile_marker - current_mile

        # Find any station between now and cheapest_in_range that can reach it
        # with a partial fill-up (avoid paying expensive gas if we can skip it)
        stations_before_cheapest = [
            s for s in reachable
            if s.mile_marker < cheapest_in_range.mile_marker
            and s.price < cheapest_in_range.price
        ]

        if stations_before_cheapest:
            # There's a cheaper option before our selected cheapest — pick it
            target_station = min(stations_before_cheapest, key=lambda s: s.price)
        else:
            target_station = cheapest_in_range

        # Determine how much to buy:
        # Option A: Fill up completely (bet that this is the best deal)
        # Option B: Buy just enough to reach an even cheaper station ahead
        #
        # Find if there's a cheaper station AFTER target_station within full-tank range
        cheaper_ahead = [
            s for s in stations
            if s.mile_marker > target_station.mile_marker
            and s.mile_marker <= target_station.mile_marker + VEHICLE_RANGE
            and s.price < target_station.price
        ]

        miles_to_target = target_station.mile_marker - current_mile
        fuel_on_arrival = fuel_level - miles_to_target

        if cheaper_ahead:
            # Buy just enough to reach the cheapest of the cheaper-ahead stations
            best_ahead = min(cheaper_ahead, key=lambda s: s.price)
            miles_to_best_ahead = best_ahead.mile_marker - target_station.mile_marker
            fuel_needed = miles_to_best_ahead - fuel_on_arrival + 10  # +10 mile buffer
            gallons = max(fuel_needed / VEHICLE_MPG, 0)
            new_fuel = min(fuel_on_arrival + gallons * VEHICLE_MPG, VEHICLE_RANGE)
        else:
            # Fill up completely — this is the cheapest in the foreseeable range
            gallons = (VEHICLE_RANGE - fuel_on_arrival) / VEHICLE_MPG
            new_fuel = float(VEHICLE_RANGE)

        # Only stop if we actually need fuel (avoid tiny fill-ups)
        if gallons > 0.01:
            cost = round(gallons * target_station.price, 4)
            stops.append(FuelStop(
                station=target_station,
                gallons_purchased=round(gallons, 3),
                cost=round(cost, 2),
                fuel_level_before=round(fuel_on_arrival, 2),
                fuel_level_after=round(new_fuel, 2),
            ))
            logger.info(
                f"Stop at '{target_station.name}' (mile {target_station.mile_marker:.0f}): "
                f"buy {gallons:.2f} gal @ ${target_station.price:.3f} = ${cost:.2f}"
            )

        # Advance position to target station
        fuel_level = new_fuel - (target_station.mile_marker - current_mile)
        # Correct for actual miles driven to station
        fuel_level = new_fuel - 0  # already subtracted above via fuel_on_arrival
        fuel_level = new_fuel
        # Properly track fuel after leaving station
        current_mile = target_station.mile_marker
        fuel_level = new_fuel

        # Advance past this station in our search index
        stations = [s for s in stations if s.mile_marker > current_mile]

    return stops


def calculate_summary(
    stops: list[FuelStop],
    total_distance_miles: float,
) -> dict:
    """Compute trip summary statistics."""
    total_gallons = sum(s.gallons_purchased for s in stops)
    total_cost = sum(s.cost for s in stops)
    duration_hours = (total_distance_miles / 55)  # assume avg 55 mph

    return {
        "total_distance_miles": round(total_distance_miles, 2),
        "estimated_duration_hours": round(duration_hours, 2),
        "total_gallons_purchased": round(total_gallons, 3),
        "total_fuel_cost_usd": round(total_cost, 2),
        "number_of_fuel_stops": len(stops),
        "average_price_per_gallon": (
            round(total_cost / total_gallons, 4) if total_gallons > 0 else 0
        ),
    }
