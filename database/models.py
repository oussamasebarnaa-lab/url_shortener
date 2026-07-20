"""
SQLAlchemy models for the URL Shortener application.
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from werkzeug.security import check_password_hash, generate_password_hash

from database import db


class URL(db.Model):
    """Represents a single shortened URL record."""

    __tablename__ = "urls"

    id: int = db.Column(db.Integer, primary_key=True)
    original_url: str = db.Column(db.String(2048), nullable=False)
    short_code: str = db.Column(db.String(16), unique=True, nullable=False, index=True)
    custom_alias: Optional[str] = db.Column(db.String(64), unique=True, nullable=True)

    created_at: datetime = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    expiration_date: Optional[datetime] = db.Column(db.DateTime, nullable=True)
    last_accessed: Optional[datetime] = db.Column(db.DateTime, nullable=True)

    click_count: int = db.Column(db.Integer, default=0, nullable=False)
    qr_code_path: Optional[str] = db.Column(db.String(256), nullable=True)
    active: bool = db.Column(db.Boolean, default=True, nullable=False)

    owner_id: Optional[int] = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)

    clicks = db.relationship("ClickEvent", backref="url", lazy=True, cascade="all, delete-orphan")

    def code(self) -> str:
        """Return the alias if set, otherwise the generated short code."""
        return self.custom_alias or self.short_code

    def short_url(self, base_url: str) -> str:
        """Build the full short URL for this record."""
        return f"{base_url.rstrip('/')}/{self.code()}"

    def is_expired(self) -> bool:
        """Return True if this link has passed its expiration date."""
        if self.expiration_date is None:
            return False
        return datetime.utcnow() > self.expiration_date

    def to_dict(self, base_url: str = "") -> dict:
        """Serialize the record to a JSON-friendly dictionary."""
        return {
            "id": self.id,
            "original_url": self.original_url,
            "short_code": self.short_code,
            "custom_alias": self.custom_alias,
            "short_url": self.short_url(base_url) if base_url else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "expiration_date": self.expiration_date.isoformat() if self.expiration_date else None,
            "last_accessed": self.last_accessed.isoformat() if self.last_accessed else None,
            "click_count": self.click_count,
            "qr_code_path": self.qr_code_path,
            "active": self.active,
            "is_expired": self.is_expired(),
        }

    def __repr__(self) -> str:
        return f"<URL {self.code()} -> {self.original_url[:40]}>"


class ClickEvent(db.Model):
    """Records an individual click for analytics / click history."""

    __tablename__ = "click_events"

    id: int = db.Column(db.Integer, primary_key=True)
    url_id: int = db.Column(db.Integer, db.ForeignKey("urls.id"), nullable=False)
    timestamp: datetime = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    referrer: Optional[str] = db.Column(db.String(512), nullable=True)
    user_agent: Optional[str] = db.Column(db.String(256), nullable=True)

    def __repr__(self) -> str:
        return f"<ClickEvent url_id={self.url_id} at={self.timestamp}>"


class User(db.Model):
    """A registered user who can own shortened links and view a personal dashboard."""

    __tablename__ = "users"

    id: int = db.Column(db.Integer, primary_key=True)
    username: str = db.Column(db.String(80), unique=True, nullable=False)
    email: str = db.Column(db.String(120), unique=True, nullable=False)
    password_hash: str = db.Column(db.String(256), nullable=False)
    created_at: datetime = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    urls = db.relationship("URL", backref="owner", lazy=True)

    def set_password(self, password: str) -> None:
        """Hash and store the given plaintext password."""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        """Verify a plaintext password against the stored hash."""
        return check_password_hash(self.password_hash, password)

    def __repr__(self) -> str:
        return f"<User {self.username}>"
