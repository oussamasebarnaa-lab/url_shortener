"""Unit tests for URL/alias validation and expiration parsing."""

from datetime import datetime

import pytest

from utils.helpers import is_valid_alias, is_valid_url, parse_expiration


class TestIsValidUrl:
    def test_valid_https_url(self):
        assert is_valid_url("https://example.com") is True

    def test_valid_http_url(self):
        assert is_valid_url("http://example.com/path?query=1") is True

    def test_missing_scheme_is_invalid(self):
        assert is_valid_url("example.com") is False

    def test_invalid_scheme_is_rejected(self):
        assert is_valid_url("ftp://example.com") is False

    def test_empty_string_is_invalid(self):
        assert is_valid_url("") is False

    def test_none_is_invalid(self):
        assert is_valid_url(None) is False

    def test_overly_long_url_is_invalid(self):
        assert is_valid_url("https://example.com/" + "a" * 3000) is False


class TestIsValidAlias:
    def test_valid_alias(self):
        assert is_valid_alias("my-link_1") is True

    def test_too_short_alias_is_invalid(self):
        assert is_valid_alias("ab") is False

    def test_reserved_alias_is_invalid(self):
        assert is_valid_alias("api") is False
        assert is_valid_alias("dashboard") is False

    def test_alias_with_invalid_characters(self):
        assert is_valid_alias("has space") is False
        assert is_valid_alias("has/slash") is False

    def test_empty_alias_is_invalid(self):
        assert is_valid_alias("") is False


class TestParseExpiration:
    def test_never_returns_none(self):
        assert parse_expiration("never") is None

    def test_1day_returns_future_datetime(self):
        result = parse_expiration("1day")
        assert result is not None
        assert result > datetime.utcnow()

    def test_custom_requires_date(self):
        with pytest.raises(ValueError):
            parse_expiration("custom", None)

    def test_custom_parses_valid_date(self):
        result = parse_expiration("custom", "2030-01-01")
        assert result == datetime(2030, 1, 1)

    def test_unknown_option_raises(self):
        with pytest.raises(ValueError):
            parse_expiration("not-a-real-option")
