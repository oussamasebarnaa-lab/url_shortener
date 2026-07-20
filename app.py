"""
URL Shortener application entry point.

Run with:
    python app.py
or:
    flask run
"""

from __future__ import annotations

import logging
import os

from flask import Flask, render_template
from flask_wtf import CSRFProtect

from config import config_map
from database import db

csrf = CSRFProtect()


def create_app(config_name: str = None) -> Flask:
    """Application factory.

    Args:
        config_name: One of "development", "production", "testing", or
            None to read from the FLASK_ENV environment variable.

    Returns:
        A configured Flask application instance.
    """
    config_name = config_name or os.environ.get("FLASK_ENV", "development")

    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_map.get(config_name, config_map["default"]))

    os.makedirs(app.instance_path, exist_ok=True)
    os.makedirs(app.config["QR_CODE_FOLDER"], exist_ok=True)

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    db.init_app(app)
    csrf.init_app(app)

    from routes.main import main_bp
    from routes.api import api_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(api_bp, url_prefix="/api")
    # API endpoints use JSON; CSRF protection is for browser form submissions.
    csrf.exempt(api_bp)

    register_error_handlers(app)

    with app.app_context():
        db.create_all()

    return app


def register_error_handlers(app: Flask) -> None:
    """Attach custom error pages for common HTTP error codes."""

    @app.errorhandler(404)
    def not_found(_error):
        return render_template("404.html"), 404

    @app.errorhandler(500)
    def server_error(_error):
        return render_template("500.html"), 500


app = create_app()

if __name__ == "__main__":
    app.run(debug=app.config.get("DEBUG", False), host="0.0.0.0", port=5000)
