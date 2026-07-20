"""
General helper functions: URL validation, alias validation, expiration
date parsing, and simple input sanitization helpers.
"""

from __future__ import annotations

import re
from datetime import datetime, timedelta
from typing import Optional
from urllib.parse import urlparse

# Reserved paths that must never be used as short codes / aliases, since
# they collide with real application routes.
RESERVED_ALIASES = {
    "api",
    "static",
    "dashboard",
    "login",
    "logout",
    "register",
    "analytics",
    "edit",
    "delete",
    "admin",
    "about",
    "index",
    "",
}

_ALIAS_PATTERN = re.compile(r"^[A-Za-z0-9_-]{3,32}$")


def is_valid_url(url: str) -> bool:
    """Validate that a string is a well-formed http(s) URL.

    Args:
        url: The URL string to validate.

    Returns:
        True if the URL has an http/https scheme and a network location.
    """
    if not url or len(url) > 2048:
        return False
    try:
        result = urlparse(url)
    except ValueError:
        return False
    return result.scheme in ("http", "https") and bool(result.netloc)


def is_valid_alias(alias: str) -> bool:
    """Validate a custom alias.

    Aliases must be 3-32 characters, alphanumeric plus dashes/underscores,
    and must not collide with reserved application routes.

    Args:
        alias: The proposed alias string.

    Returns:
        True if the alias is syntactically valid and not reserved.
    """
    if not alias:
        return False
    if alias.lower() in RESERVED_ALIASES:
        return False
    return bool(_ALIAS_PATTERN.match(alias))


def parse_expiration(option: str, custom_date: Optional[str] = None) -> Optional[datetime]:
    """Translate an expiration option into a concrete datetime (or None).

    Args:
        option: One of "never", "1day", "7days", "30days", "custom".
        custom_date: ISO date string (YYYY-MM-DD) used when option == "custom".

    Returns:
        A datetime marking expiration, or None if the link never expires.

    Raises:
        ValueError: If option is "custom" but custom_date is missing/invalid.
    """
    now = datetime.utcnow()
    mapping = {
        "never": None,
        "1day": now + timedelta(days=1),
        "7days": now + timedelta(days=7),
        "30days": now + timedelta(days=30),
    }

    if option in mapping:
        return mapping[option]

    if option == "custom":
        if not custom_date:
            raise ValueError("A custom expiration date is required.")
        try:
            return datetime.strptime(custom_date, "%Y-%m-%d")
        except ValueError as exc:
            raise ValueError("Custom expiration date must be in YYYY-MM-DD format.") from exc

    raise ValueError(f"Unknown expiration option: {option}")


def sanitize_text(value: str, max_length: int = 256) -> str:
    """Strip whitespace and truncate free-text input defensively.

    This is a defense-in-depth helper; output is still rendered through
    Jinja2's autoescaping, which is the primary XSS defense.

    Args:
        value: Raw input string.
        max_length: Maximum allowed length.

    Returns:
        A trimmed, length-limited string.
    """
    if value is None:
        return ""
    return value.strip()[:max_length]
