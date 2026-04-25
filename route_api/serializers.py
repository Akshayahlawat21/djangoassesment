"""
DRF Serializers for the Fuel Route API.
"""
from rest_framework import serializers


# ── Input ──────────────────────────────────────────────────────────────────────

class RouteRequestSerializer(serializers.Serializer):
    """Validates the incoming POST body."""
    start = serializers.CharField(
        max_length=200,
        help_text="Starting location within the USA (city, state or full address).",
    )
    finish = serializers.CharField(
        max_length=200,
        help_text="Destination location within the USA.",
    )


# ── Output ─────────────────────────────────────────────────────────────────────

class FuelStopSerializer(serializers.Serializer):
    """Represents a single planned fuel stop."""
    name = serializers.CharField()
    address = serializers.CharField()
    city = serializers.CharField()
    state = serializers.CharField()
    lat = serializers.FloatField()
    lon = serializers.FloatField()
    price_per_gallon = serializers.FloatField()
    gallons_purchased = serializers.FloatField()
    cost_usd = serializers.FloatField()
    mile_marker = serializers.FloatField()
    off_route_miles = serializers.FloatField()
    fuel_level_before_miles = serializers.FloatField()
    fuel_level_after_miles = serializers.FloatField()


class RouteSummarySerializer(serializers.Serializer):
    total_distance_miles = serializers.FloatField()
    estimated_duration_hours = serializers.FloatField()
    total_gallons_purchased = serializers.FloatField()
    total_fuel_cost_usd = serializers.FloatField()
    number_of_fuel_stops = serializers.IntegerField()
    average_price_per_gallon = serializers.FloatField()


class RouteResponseSerializer(serializers.Serializer):
    """Full API response shape."""
    start = serializers.CharField()
    finish = serializers.CharField()
    route_geometry = serializers.ListField(
        child=serializers.ListField(child=serializers.FloatField()),
        help_text="List of [lat, lon] points describing the route polyline.",
    )
    fuel_stops = FuelStopSerializer(many=True)
    summary = RouteSummarySerializer()
