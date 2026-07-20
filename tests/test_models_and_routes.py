"""Integration tests covering database operations, redirects, and the API."""

from datetime import datetime, timedelta

from database import db
from database.models import URL


class TestDatabaseOperations:
    def test_create_and_query_url(self, app):
        with app.app_context():
            link = URL(original_url="https://example.com", short_code="abc123")
            db.session.add(link)
            db.session.commit()

            fetched = URL.query.filter_by(short_code="abc123").first()
            assert fetched is not None
            assert fetched.original_url == "https://example.com"
            assert fetched.click_count == 0
            assert fetched.active is True

    def test_expired_link_detection(self, app):
        with app.app_context():
            link = URL(
                original_url="https://example.com",
                short_code="exp001",
                expiration_date=datetime.utcnow() - timedelta(days=1),
            )
            assert link.is_expired() is True

    def test_non_expiring_link(self, app):
        with app.app_context():
            link = URL(original_url="https://example.com", short_code="perm001")
            assert link.is_expired() is False


class TestRedirectLogic:
    def test_redirect_to_original_url(self, client, app):
        with app.app_context():
            link = URL(original_url="https://example.org", short_code="red001")
            db.session.add(link)
            db.session.commit()

        response = client.get("/red001", follow_redirects=False)
        assert response.status_code == 302
        assert response.headers["Location"] == "https://example.org"

    def test_increments_click_count(self, client, app):
        with app.app_context():
            link = URL(original_url="https://example.org", short_code="red002")
            db.session.add(link)
            db.session.commit()

        client.get("/red002")
        client.get("/red002")

        with app.app_context():
            updated = URL.query.filter_by(short_code="red002").first()
            assert updated.click_count == 2

    def test_unknown_code_returns_404(self, client):
        response = client.get("/does-not-exist")
        assert response.status_code == 404

    def test_expired_link_returns_410(self, client, app):
        with app.app_context():
            link = URL(
                original_url="https://example.org",
                short_code="exp002",
                expiration_date=datetime.utcnow() - timedelta(days=1),
            )
            db.session.add(link)
            db.session.commit()

        response = client.get("/exp002")
        assert response.status_code == 410


class TestApiEndpoints:
    def test_shorten_via_api(self, client):
        response = client.post("/api/shorten", json={"url": "https://example.com"})
        assert response.status_code == 201
        data = response.get_json()
        assert data["original_url"] == "https://example.com"
        assert "short_code" in data

    def test_shorten_rejects_invalid_url(self, client):
        response = client.post("/api/shorten", json={"url": "not-a-url"})
        assert response.status_code == 400

    def test_get_delete_lifecycle(self, client):
        create_resp = client.post("/api/shorten", json={"url": "https://example.com"})
        code = create_resp.get_json()["short_code"]

        get_resp = client.get(f"/api/{code}")
        assert get_resp.status_code == 200

        delete_resp = client.delete(f"/api/{code}")
        assert delete_resp.status_code == 200

        missing_resp = client.get(f"/api/{code}")
        assert missing_resp.status_code == 404
