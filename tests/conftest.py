"""Shared pytest fixtures for the test suite."""

import pytest

from app import create_app
from database import db


@pytest.fixture
def app():
    """Create an application configured for testing with an in-memory DB."""
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    """A Flask test client bound to the testing app."""
    return app.test_client()
