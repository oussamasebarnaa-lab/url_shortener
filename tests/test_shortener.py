"""Unit tests for short code generation."""

import pytest

from utils.shortener import generate_short_code, generate_unique_short_code


class TestGenerateShortCode:
    def test_length_within_bounds(self):
        for _ in range(50):
            code = generate_short_code(6, 8)
            assert 6 <= len(code) <= 8

    def test_alphanumeric_only(self):
        code = generate_short_code(6, 8)
        assert code.isalnum()


class TestGenerateUniqueShortCode:
    def test_returns_code_when_no_collision(self):
        code = generate_unique_short_code(lambda c: False, 6, 8)
        assert 6 <= len(code) <= 8

    def test_retries_on_collision_then_succeeds(self):
        calls = {"count": 0}

        def exists_fn(code):
            calls["count"] += 1
            return calls["count"] < 3  # First two calls "collide".

        code = generate_unique_short_code(exists_fn, 6, 8)
        assert code
        assert calls["count"] == 3

    def test_raises_after_max_attempts(self):
        with pytest.raises(RuntimeError):
            generate_unique_short_code(lambda c: True, 6, 8, max_attempts=5)
