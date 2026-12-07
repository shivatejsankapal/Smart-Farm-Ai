"""
AI-Based Smart Crop Recommendation System for Local Farmers
Configuration Management Module
Loads environment variables and defines environment-specific configuration classes.
"""

import os
from datetime import timedelta
from pathlib import Path
from dotenv import load_dotenv

# Base directory of the application
BASE_DIR = Path(__file__).resolve().parent

# Architectural Directory Paths
FRONTEND_DIR = BASE_DIR / 'frontend'
TEMPLATES_DIR = FRONTEND_DIR / 'templates'
STATIC_DIR = FRONTEND_DIR / 'static'
DATASET_DIR = BASE_DIR / 'dataset'
AI_ENGINE_DIR = BASE_DIR / 'ai_engine'
SAVED_MODELS_DIR = AI_ENGINE_DIR / 'saved_models'
BACKEND_DIR = BASE_DIR / 'backend'
REPORTS_DIR = BASE_DIR / 'reports'

# Load environment variables from .env file
ENV_PATH = BASE_DIR / '.env'
if ENV_PATH.exists():
    load_dotenv(ENV_PATH)
else:
    load_dotenv(BASE_DIR / '.env.example')

class Config:
    """Base application configuration."""
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'krishi-mitra-dev-insecure-secret-key-replace-in-env'
    
    # Database Configuration
    DATABASE_URL = os.environ.get('DATABASE_URL')
    if DATABASE_URL:
        SQLALCHEMY_DATABASE_URI = DATABASE_URL
    else:
        # Default local SQLite database file in the project root
        DB_FILE = BASE_DIR / 'crop_recommendation.db'
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{DB_FILE.as_posix()}"
        
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Session, Cookie, Upload & CSRF Security Hardening
    WTF_CSRF_ENABLED = True
    MAX_CONTENT_LENGTH = int(os.environ.get('MAX_CONTENT_LENGTH', 16 * 1024 * 1024))
    CORS_ORIGINS = [
        o.strip() for o in os.environ.get('CORS_ORIGINS', '').split(',') if o.strip()
    ]
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    SESSION_COOKIE_SECURE = False
    SESSION_COOKIE_NAME = 'krishimitra_session'
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SAMESITE = 'Lax'
    REMEMBER_COOKIE_SECURE = False
    REMEMBER_COOKIE_DURATION = timedelta(days=14)
    PERMANENT_SESSION_LIFETIME = timedelta(hours=24)
    PASSWORD_RESET_TOKEN_EXPIRY_MINUTES = 30
    
    # Third-Party Weather API
    OPENWEATHER_API_KEY = os.environ.get('OPENWEATHER_API_KEY') or os.environ.get('WEATHER_API_KEY', '')
    WEATHER_API_KEY = OPENWEATHER_API_KEY
    OPEN_METEO_BASE_URL = 'https://api.open-meteo.com/v1/forecast'
    
    # Generative AI Chatbot (Step 11: Krishi Mitra AI)
    AI_API_KEY = os.environ.get('AI_API_KEY', '')
    AI_MODEL = os.environ.get('AI_MODEL', 'gemini-1.5-flash')
    AI_PROVIDER = os.environ.get('AI_PROVIDER', 'gemini')
    
    # Application Metadata
    APP_NAME = "AI Smart Crop Recommendation System"
    APP_VERSION = "1.0.0-step2"
    SUPPORTED_LANGUAGES = ['en', 'kn', 'mr', 'hi']

    # Configurable Field Mapping Provider (No Paid API Keys Hard-Coded)
    MAP_PROVIDER = os.environ.get('MAP_PROVIDER', 'leaflet_osm')  # 'leaflet_osm' | 'custom_tile' | 'manual_only'
    MAP_TILE_URL = os.environ.get('MAP_TILE_URL', 'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png')
    MAP_ATTRIBUTION = os.environ.get('MAP_ATTRIBUTION', '&copy; OpenStreetMap contributors')
    MAP_SUPPORT_BOUNDARY_DRAW = os.environ.get('MAP_SUPPORT_BOUNDARY_DRAW', 'true').strip().lower() in ('1', 'true', 'yes')

    # Satellite Imagery & Remote Sensing Provider Configuration (Secrets via Environment Variables Only)
    SATELLITE_PROVIDER = os.environ.get('SATELLITE_PROVIDER', 'stac_sentinel2')  # 'copernicus_cdse' | 'stac_sentinel2' | 'gee' | 'disabled'
    SATELLITE_STAC_URL = os.environ.get('SATELLITE_STAC_URL', 'https://earth-search.aws.element84.com/v1')
    COPERNICUS_CLIENT_ID = os.environ.get('COPERNICUS_CLIENT_ID', '')
    COPERNICUS_CLIENT_SECRET = os.environ.get('COPERNICUS_CLIENT_SECRET', '')
    COPERNICUS_TOKEN_URL = os.environ.get(
        'COPERNICUS_TOKEN_URL',
        'https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token'
    )
    COPERNICUS_STATS_URL = os.environ.get(
        'COPERNICUS_STATS_URL',
        'https://sh.dataspace.copernicus.eu/api/v1/statistics'
    )
    COPERNICUS_CATALOG_URL = os.environ.get(
        'COPERNICUS_CATALOG_URL',
        'https://sh.dataspace.copernicus.eu/api/v1/catalog/1.0.0/search'
    )
    GEE_PROJECT_ID = os.environ.get('GEE_PROJECT_ID', '')
    GEE_SERVICE_ACCOUNT_JSON = os.environ.get('GEE_SERVICE_ACCOUNT_JSON', '')
    SATELLITE_MAX_CLOUD_PCT = float(os.environ.get('SATELLITE_MAX_CLOUD_PCT', '30'))
    SATELLITE_CACHE_HOURS = int(os.environ.get('SATELLITE_CACHE_HOURS', '24'))
    SATELLITE_REQUEST_TIMEOUT = int(os.environ.get('SATELLITE_REQUEST_TIMEOUT', '10'))

class DevelopmentConfig(Config):
    """Development environment configuration."""
    DEBUG = True
    TESTING = False

class TestingConfig(Config):
    """Testing environment configuration."""
    DEBUG = False
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    WTF_CSRF_ENABLED = False
    SESSION_COOKIE_SECURE = False
    REMEMBER_COOKIE_SECURE = False

class ProductionConfig(Config):
    """Production environment configuration."""
    DEBUG = False
    TESTING = False
    SESSION_COOKIE_SECURE = True
    REMEMBER_COOKIE_SECURE = True

# Mapping config names to classes
CONFIG_MAP = {
    'development': DevelopmentConfig,
    'testing': TestingConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}

def get_config(env_name=None):
    """Helper to retrieve configuration by name, class, or from FLASK_ENV / FLASK_DEBUG."""
    if isinstance(env_name, type) and issubclass(env_name, Config):
        return env_name
    if not env_name:
        flask_debug = os.environ.get('FLASK_DEBUG', 'false').lower() in ('true', '1', 't')
        env_name = 'development' if flask_debug else os.environ.get('FLASK_ENV', 'default')
    return CONFIG_MAP.get(str(env_name).lower(), DevelopmentConfig)
