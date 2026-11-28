"""Comprehensive tests for src/scraper.py utility functions."""

import pytest

from src.scraper import build_hotel_url, calculate_genius_price, parse_price


# ---------------------------------------------------------------------------
# build_hotel_url
# ---------------------------------------------------------------------------


class TestBuildHotelUrl:
    """Tests for build_hotel_url."""

    def test_build_url_strips_existing_params(self) -> None:
        url = build_hotel_url(
            "https://www.booking.com/hotel/il/example.html?aid=123&label=foo",
            checkin="2026-12-01",
            checkout="2026-12-05",
            adults=2,
            rooms=1,
            currency="ILS",
        )
        assert "aid=" not in url
        assert "label=" not in url
        assert "checkin=2026-12-01" in url
        assert "checkout=2026-12-05" in url
        assert "group_adults=2" in url
        assert "no_rooms=1" in url
        assert "selected_currency=ILS" in url

    def test_build_url_no_existing_params(self) -> None:
        url = build_hotel_url(
            "https://www.booking.com/hotel/il/example.html",
            checkin="2026-12-01",
            checkout="2026-12-05",
            adults=1,
            rooms=1,
            currency="USD",
        )
        assert "checkin=2026-12-01" in url
        assert "selected_currency=USD" in url

    def test_build_url_preserves_path(self) -> None:
        url = build_hotel_url(
            "https://www.booking.com/hotel/il/example.html?aid=123",
            checkin="2026-12-01",
            checkout="2026-12-05",
            adults=2,
            rooms=1,
            currency="ILS",
        )
        assert url.startswith("https://www.booking.com/hotel/il/example.html?")


# ---------------------------------------------------------------------------
# parse_price
# ---------------------------------------------------------------------------


class TestParsePrice:
    """Tests for parse_price."""

    def test_parse_price_shekel(self) -> None:
        assert parse_price("₪ 1,234") == 1234

    def test_parse_price_dollar(self) -> None:
        assert parse_price("$890") == 890

    def test_parse_price_us_dollar(self) -> None:
        assert parse_price("US$1 200") == 1200

    def test_parse_price_euro(self) -> None:
        assert parse_price("€1.299") == 1299

    def test_parse_price_empty(self) -> None:
        assert parse_price("") is None

    def test_parse_price_none(self) -> None:
        assert parse_price(None) is None

    def test_parse_price_no_digits(self) -> None:
        assert parse_price("N/A") is None


# ---------------------------------------------------------------------------
# calculate_genius_price
# ---------------------------------------------------------------------------


class TestCalculateGeniusPrice:
    """Tests for calculate_genius_price."""

    def test_genius_price_15_percent(self) -> None:
        assert calculate_genius_price(1000, 0.15) == 850

    def test_genius_price_zero_discount(self) -> None:
        assert calculate_genius_price(1000, 0.0) == 1000
