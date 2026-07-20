"""
Short code generation utilities.

Generates random alphanumeric short codes and checks them against the
database for uniqueness before they are used.
"""

from __future__ import annotations

import logging
import random
import string
from typing import Callable

logger = logging.getLogger(__name__)

_ALPHABET = string.ascii_letters + string.digits


def generate_short_code(min_length: int = 6, max_length: int = 8) -> str:
    """Generate a random alphanumeric short code.

    Args:
        min_length: Minimum length of the generated code.
        max_length: Maximum length of the generated code.

    Returns:
        A random string composed of letters and digits.
    """
    length = random.randint(min_length, max_length)
    return "".join(random.choice(_ALPHABET) for _ in range(length))


def generate_unique_short_code(
    exists_fn: Callable[[str], bool],
    min_length: int = 6,
    max_length: int = 8,
    max_attempts: int = 25,
) -> str:
    """Generate a short code guaranteed not to collide with an existing one.

    Args:
        exists_fn: Callable that returns True if a code is already taken.
        min_length: Minimum code length.
        max_length: Maximum code length.
        max_attempts: Number of attempts before giving up and raising.

    Returns:
        A short code that does not currently exist according to exists_fn.

    Raises:
        RuntimeError: If a unique code could not be generated after
            max_attempts tries (extremely unlikely for reasonable lengths).
    """
    for attempt in range(max_attempts):
        code = generate_short_code(min_length, max_length)
        if not exists_fn(code):
            return code
        logger.warning("Short code collision on attempt %s: %s", attempt, code)

    raise RuntimeError("Could not generate a unique short code; try again.")
