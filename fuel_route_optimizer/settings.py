
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = 'django-insecure-fuel-route-optimizer-assessment-key-2024'

DEBUG = True

ALLOWED_HOSTS = ['*']

INSTALLED_APPS = [
    ,
    ,
    ,
    ,
    ,
]

MIDDLEWARE = [
    ,
    ,
]

ROOT_URLCONF = 'fuel_route_optimizer.urls'

TEMPLATES = [
    {
        : 'django.template.backends.django.DjangoTemplates',
        : [],
        : True,
        : {
            : [
                ,
            ],
        },
    },
]

WSGI_APPLICATION = 'fuel_route_optimizer.wsgi.application'

DATABASES = {
    : {
        : 'django.db.backends.sqlite3',
        : BASE_DIR / 'db.sqlite3',
    }
}

STATIC_URL = 'static/'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

REST_FRAMEWORK = {
    : [
        ,
    ],
    : [
        ,
    ],
}


FUEL_CSV_PATH = BASE_DIR / 'fuel-prices-for-be-assessment.csv'


GEOCODING_CACHE_PATH = BASE_DIR / 'geocoding_cache.json'


VEHICLE_RANGE_MILES = 500
VEHICLE_MPG = 10


MAX_OFF_ROUTE_MILES = 10


ROUTE_SAMPLE_INTERVAL_MILES = 30


OSRM_BASE_URL = 'http://router.project-osrm.org'
