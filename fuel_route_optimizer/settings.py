"""
Django settings for fuel_route_optimizer project.
"""
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = 'django-insecure-fuel-route-optimizer-assessment-key-2024'

DEBUG = True

ALLOWED_HOSTS = ['*']

INSTALLED_APPS = [
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.staticfiles',
    'rest_framework',
    'route_api',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.middleware.common.CommonMiddleware',
]

ROOT_URLCONF = 'fuel_route_optimizer.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
            ],
        },
    },
]

WSGI_APPLICATION = 'fuel_route_optimizer.wsgi.application'

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

STATIC_URL = 'static/'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

REST_FRAMEWORK = {
    'DEFAULT_RENDERER_CLASSES': [
        'rest_framework.renderers.JSONRenderer',
    ],
    'DEFAULT_PARSER_CLASSES': [
        'rest_framework.parsers.JSONParser',
    ],
}

# Path to fuel prices CSV
FUEL_CSV_PATH = BASE_DIR / 'fuel-prices-for-be-assessment.csv'

# Geocoding cache file (persists between restarts)
GEOCODING_CACHE_PATH = BASE_DIR / 'geocoding_cache.json'

# Vehicle constraints
VEHICLE_RANGE_MILES = 500
VEHICLE_MPG = 10

# Max distance a fuel station can be off-route (miles)
MAX_OFF_ROUTE_MILES = 10

# Route sampling interval (miles)
ROUTE_SAMPLE_INTERVAL_MILES = 30

# OSRM public server
OSRM_BASE_URL = 'http://router.project-osrm.org'
