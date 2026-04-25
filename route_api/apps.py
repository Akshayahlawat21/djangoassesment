"""
route_api AppConfig.

On application startup (ready()), loads the fuel CSV and builds
the KDTree so all subsequent requests are fast.
"""
import logging

from django.apps import AppConfig

logger = logging.getLogger(__name__)


class RouteApiConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "route_api"

    def ready(self):
        """
        Called once when Django starts.
        Loads fuel data into memory and builds spatial index.
        Skips during management commands that don't need data (e.g. migrate).
        """
        import sys
        # Avoid loading during manage.py migrate / makemigrations
        SKIP_CMDS = ("migrate", "makemigrations", "collectstatic", "check",
                     "shell", "dbshell", "inspectdb", "showmigrations")
        if any(cmd in sys.argv for cmd in SKIP_CMDS):
            return

        from django.conf import settings
        from .services.fuel_data import load_fuel_data

        csv_path = settings.FUEL_CSV_PATH
        cache_path = settings.GEOCODING_CACHE_PATH

        logger.info("RouteApiConfig.ready(): loading fuel data…")
        try:
            load_fuel_data(csv_path, cache_path)
        except Exception as e:
            logger.error(f"Failed to load fuel data: {e}")
