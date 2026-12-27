
import os
from pathlib import Path
from dotenv import load_dotenv

basedir = Path(__file__).resolve().parent
load_dotenv(basedir / '.env')


class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'community-food-rescue-secret-key-2026'

    # Database configuration
    # Uses DATABASE_URL if configured; otherwise uses the existing SQLite database.
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or (
        f"sqlite:///{basedir / 'community_food_rescue.db'}"
    )

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # App Settings
    ITEMS_PER_PAGE = 10
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB max upload

    # Proximity matching parameters
    DEFAULT_MAX_DISTANCE_KM = 25.0
    URGENCY_EXPIRY_THRESHOLD_HOURS = 24.0


class DevelopmentConfig(Config):
    DEBUG = True


class TestingConfig(Config):
    TESTING = True
    # Uses the same configured database path unless overridden.
    SQLALCHEMY_DATABASE_URI = Config.SQLALCHEMY_DATABASE_URI
    WTF_CSRF_ENABLED = False


class ProductionConfig(Config):
    DEBUG = False
    # Set a secure SECRET_KEY in the production environment.
    SECRET_KEY = os.environ.get('SECRET_KEY', 'change-this-in-production')


config_by_name = {
    'development': DevelopmentConfig,
    'testing': TestingConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}
