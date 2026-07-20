"""Database package: exposes the shared SQLAlchemy instance."""

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
