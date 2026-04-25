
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
    
    id: int
    name: str
    address: str
    city: str
    state: str
    lat: float
    lon: float
    price: float
    mile_marker: float          
    off_route_miles: float      


@dataclass
class FuelStop:
    
    station: StationOnRoute
    gallons_purchased: float
    cost: float
    fuel_level_before: float    
    fuel_level_after: float     


def build_stations_on_route(
    waypoints: list[dict],
    total_distance_miles: float,
) -> list[StationOnRoute]:
    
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

    
    stations = [s for s in seen.values() if s.mile_marker < total_distance_miles]
    stations.sort(key=lambda s: s.mile_marker)

    logger.info(f"Found {len(stations)} unique stations along route.")
    return stations


def optimize_fuel_stops(
    stations: list[StationOnRoute],
    total_distance_miles: float,
) -> list[FuelStop]:
    
    if not stations:
        
        if total_distance_miles <= VEHICLE_RANGE:
            return []
        raise ValueError(
            
        )

    stops: list[FuelStop] = []
    fuel_level = float(VEHICLE_RANGE)   
    current_mile = 0.0

    i = 0  

    while current_mile < total_distance_miles:
        remaining_route = total_distance_miles - current_mile
        fuel_needed_to_finish = remaining_route

        
        if fuel_level >= fuel_needed_to_finish:
            break

        
        reachable = [
            s for s in stations
            if current_mile < s.mile_marker <= current_mile + fuel_level
        ]

        if not reachable:
            raise ValueError(
                
                
            )

        
        
        
        cheapest_in_range = min(reachable, key=lambda s: s.price)

        
        
        miles_to_cheapest = cheapest_in_range.mile_marker - current_mile

        
        
        stations_before_cheapest = [
            s for s in reachable
            if s.mile_marker < cheapest_in_range.mile_marker
            and s.price < cheapest_in_range.price
        ]

        if stations_before_cheapest:
            
            target_station = min(stations_before_cheapest, key=lambda s: s.price)
        else:
            target_station = cheapest_in_range

        
        
        
        
        
        cheaper_ahead = [
            s for s in stations
            if s.mile_marker > target_station.mile_marker
            and s.mile_marker <= target_station.mile_marker + VEHICLE_RANGE
            and s.price < target_station.price
        ]

        miles_to_target = target_station.mile_marker - current_mile
        fuel_on_arrival = fuel_level - miles_to_target

        if cheaper_ahead:
            
            best_ahead = min(cheaper_ahead, key=lambda s: s.price)
            miles_to_best_ahead = best_ahead.mile_marker - target_station.mile_marker
            fuel_needed = miles_to_best_ahead - fuel_on_arrival + 10  
            gallons = max(fuel_needed / VEHICLE_MPG, 0)
            new_fuel = min(fuel_on_arrival + gallons * VEHICLE_MPG, VEHICLE_RANGE)
        else:
            
            gallons = (VEHICLE_RANGE - fuel_on_arrival) / VEHICLE_MPG
            new_fuel = float(VEHICLE_RANGE)

        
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
                
                
            )

        
        fuel_level = new_fuel - (target_station.mile_marker - current_mile)
        
        fuel_level = new_fuel - 0  
        fuel_level = new_fuel
        
        current_mile = target_station.mile_marker
        fuel_level = new_fuel

        
        stations = [s for s in stations if s.mile_marker > current_mile]

    return stops


def calculate_summary(
    stops: list[FuelStop],
    total_distance_miles: float,
) -> dict:
    
    total_gallons = sum(s.gallons_purchased for s in stops)
    total_cost = sum(s.cost for s in stops)
    duration_hours = (total_distance_miles / 55)  

    return {
        : round(total_distance_miles, 2),
        : round(duration_hours, 2),
        : round(total_gallons, 3),
        : round(total_cost, 2),
        : len(stops),
        : (
            round(total_cost / total_gallons, 4) if total_gallons > 0 else 0
        ),
    }
