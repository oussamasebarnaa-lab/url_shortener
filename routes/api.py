"""
JSON REST API for the URL Shortener.

Endpoints:
    POST   /api/shorten   - create a new short URL
    GET    /api/<code>    - fetch metadata for a short code
    PUT    /api/<code>    - update the original URL / alias / expiration
    DELETE /api/<code>    - delete a short URL
"""

from __future__ import annotations

import logging

from flask import Blueprint, current_app, jsonify, request

from database import db
from database.models import URL
from utils.helpers import is_valid_alias, is_valid_url, parse_expiration, sanitize_text
from utils.qr import generate_qr_code
from utils.shortener import generate_unique_short_code

logger = logging.getLogger(__name__)

api_bp = Blueprint("api", __name__)


def _code_exists(code: str) -> bool:
    return db.session.query(
        URL.query.filter((URL.short_code == code) | (URL.custom_alias == code)).exists()
    ).scalar()


def _find_link(code: str) -> URL | None:
    return URL.query.filter((URL.short_code == code) | (URL.custom_alias == code)).first()


@api_bp.route("/shorten", methods=["POST"])
def api_shorten():
    """Create a new shortened URL from a JSON payload.

    Expected JSON body:
        {
            "url": "https://example.com",
            "alias": "optional-custom-alias",
            "expiration_option": "never|1day|7days|30days|custom",
            "custom_date": "YYYY-MM-DD"  # only if expiration_option == custom
        }
    """
    data = request.get_json(silent=True) or {}
    original_url = sanitize_text(data.get("url", ""), 2048)
    alias = sanitize_text(data.get("alias", ""), 64)
    expiration_option = data.get("expiration_option", "never")
    custom_date = data.get("custom_date")

    if not is_valid_url(original_url):
        return jsonify({"error": "Invalid or missing 'url'."}), 400

    if alias:
        if not is_valid_alias(alias):
            return jsonify({"error": "Invalid alias format."}), 400
        if _code_exists(alias):
            return jsonify({"error": "Alias already taken."}), 409

    try:
        expiration_date = parse_expiration(expiration_option, custom_date)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    short_code = generate_unique_short_code(
        _code_exists,
        current_app.config["SHORT_CODE_MIN_LENGTH"],
        current_app.config["SHORT_CODE_MAX_LENGTH"],
    )

    link = URL(
        original_url=original_url,
        short_code=short_code,
        custom_alias=alias or None,
        expiration_date=expiration_date,
    )
    db.session.add(link)
    db.session.commit()

    base_url = current_app.config["BASE_URL"]
    try:
        qr_filename = generate_qr_code(link.short_url(base_url), link.code(), current_app.config["QR_CODE_FOLDER"])
        link.qr_code_path = qr_filename
        db.session.commit()
    except Exception:  # pragma: no cover - best effort
        logger.exception("QR generation failed for %s", link.code())

    return jsonify(link.to_dict(base_url)), 201


@api_bp.route("/<code>", methods=["GET"])
def api_get(code: str):
    """Fetch metadata for a short code."""
    link = _find_link(code)
    if link is None:
        return jsonify({"error": "Short link not found."}), 404
    return jsonify(link.to_dict(current_app.config["BASE_URL"]))


@api_bp.route("/<code>", methods=["PUT"])
def api_update(code: str):
    """Update the original URL, alias, or expiration for a short code."""
    link = _find_link(code)
    if link is None:
        return jsonify({"error": "Short link not found."}), 404

    data = request.get_json(silent=True) or {}

    if "url" in data:
        new_url = sanitize_text(data["url"], 2048)
        if not is_valid_url(new_url):
            return jsonify({"error": "Invalid 'url'."}), 400
        link.original_url = new_url

    if "alias" in data:
        new_alias = sanitize_text(data["alias"], 64)
        if new_alias and new_alias != link.custom_alias:
            if not is_valid_alias(new_alias):
                return jsonify({"error": "Invalid alias format."}), 400
            if _code_exists(new_alias):
                return jsonify({"error": "Alias already taken."}), 409
        link.custom_alias = new_alias or None

    if "expiration_option" in data:
        try:
            link.expiration_date = parse_expiration(
                data["expiration_option"], data.get("custom_date")
            )
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400

    db.session.commit()
    return jsonify(link.to_dict(current_app.config["BASE_URL"]))


@api_bp.route("/<code>", methods=["DELETE"])
def api_delete(code: str):
    """Delete a short URL by its code or alias."""
    link = _find_link(code)
    if link is None:
        return jsonify({"error": "Short link not found."}), 404

    db.session.delete(link)
    db.session.commit()
    return jsonify({"message": "Deleted successfully."}), 200
