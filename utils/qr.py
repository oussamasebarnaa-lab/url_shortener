"""
QR code generation utilities.

Generates a PNG QR code image for a given short URL and saves it to the
configured static folder so it can be served and downloaded directly.
"""

from __future__ import annotations

import logging
import os

import qrcode

logger = logging.getLogger(__name__)


def generate_qr_code(data: str, code: str, folder: str) -> str:
    """Generate a QR code PNG for the given data and save it to disk.

    Args:
        data: The content to encode (typically the full short URL).
        code: The short code / alias, used to name the file.
        folder: Absolute path to the folder where QR codes are stored.

    Returns:
        The filename (not full path) of the generated QR code image,
        relative to the static/qrcodes folder, e.g. "abc123.png".
    """
    os.makedirs(folder, exist_ok=True)

    img = qrcode.make(data)
    filename = f"{code}.png"
    filepath = os.path.join(folder, filename)
    img.save(filepath)

    logger.info("Generated QR code for %s at %s", code, filepath)
    return filename
