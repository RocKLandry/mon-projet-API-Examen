"""Configuration par environnement.

Aucune valeur sensible en dur : tout passe par des variables d'environnement
(chargées depuis .env en développement via python-dotenv, voir run.py).
"""
import os
from datetime import timedelta


class BaseConfig:
    """Configuration commune à tous les environnements."""

    SECRET_KEY = os.environ.get("SECRET_KEY", "change-me-in-env")
    JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "change-me-in-env")

    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", "sqlite:///dev.db"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    JWT_ACCESS_TOKEN_EXPIRES = timedelta(
        minutes=int(os.environ.get("JWT_ACCESS_TOKEN_EXPIRES_MIN", 30))
    )
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(
        days=int(os.environ.get("JWT_REFRESH_TOKEN_EXPIRES_DAYS", 30))
    )

    CORS_ORIGINS = os.environ.get("CORS_ORIGINS", "http://localhost:3000").split(",")

    RATELIMIT_STORAGE_URI = os.environ.get("RATELIMIT_STORAGE_URI", "memory://")
    LOGIN_RATE_LIMIT = os.environ.get("LOGIN_RATE_LIMIT", "5 per minute")

    PAGINATION_DEFAULT_PER_PAGE = int(os.environ.get("PAGINATION_DEFAULT_PER_PAGE", 20))
    PAGINATION_MAX_PER_PAGE = int(os.environ.get("PAGINATION_MAX_PER_PAGE", 100))

    DEBUG = False
    TESTING = False
    SWAGGER_ENABLED = True


class DevelopmentConfig(BaseConfig):
    DEBUG = True
    SWAGGER_ENABLED = True


class TestingConfig(BaseConfig):
    TESTING = True
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = os.environ.get("TEST_DATABASE_URL", "sqlite:///:memory:")
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=30)
    RATELIMIT_ENABLED = False
    SWAGGER_ENABLED = False


class ProductionConfig(BaseConfig):
    DEBUG = False
    SWAGGER_ENABLED = False


config_by_name = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}


def get_config(env_name: str | None = None):
    env_name = env_name or os.environ.get("FLASK_ENV", "development")
    return config_by_name.get(env_name, DevelopmentConfig)
