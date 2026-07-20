"""
Application configuration.

Loads settings from environment variables (via python-dotenv) with sensible
defaults for local development.
"""

import os
from datetime import timedelta

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    """Base configuration shared across environments."""

    SECRET_KEY: str = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production")

    SQLALCHEMY_DATABASE_URI: str = os.environ.get(
        "DATABASE_URL", f"sqlite:///{os.path.join(BASE_DIR, 'instance', 'database.db')}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS: bool = False

    # Base URL used when building short links (no trailing slash).
    BASE_URL: str = os.environ.get("BASE_URL", "http://localhost:5000")

    # Short code generation.
    SHORT_CODE_MIN_LENGTH: int = int(os.environ.get("SHORT_CODE_MIN_LENGTH", 6))
    SHORT_CODE_MAX_LENGTH: int = int(os.environ.get("SHORT_CODE_MAX_LENGTH", 8))

    # QR codes are written here (inside static so they can be served directly).
    QR_CODE_FOLDER: str = os.path.join(BASE_DIR, "static", "qrcodes")

    # CSRF protection (Flask-WTF style token stored in session).
    WTF_CSRF_ENABLED: bool = True
    WTF_CSRF_TIME_LIMIT: int = None

    # Session / cookie hardening.
    SESSION_COOKIE_HTTPONLY: bool = True
    SESSION_COOKIE_SAMESITE: str = "Lax"
    PERMANENT_SESSION_LIFETIME: timedelta = timedelta(days=7)


class DevelopmentConfig(Config):
    DEBUG = True


class ProductionConfig(Config):
    DEBUG = False
    SESSION_COOKIE_SECURE = True


class TestingConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED = False


config_map = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "testing": TestingConfig,
    "default": DevelopmentConfig,
}
