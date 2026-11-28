"""Comprehensive tests for src/storage.py."""

import json
from pathlib import Path

import pytest

from src.storage import PriceChange, load_history, save_history, update_hotel_history


# ---------------------------------------------------------------------------
# load_history
# ---------------------------------------------------------------------------

def test_load_history_missing_file(tmp_path: Path):
    """load_history returns an empty dict when the file does not exist."""
    result = load_history(tmp_path / "nonexistent.json")
    assert result == {}


def test_load_history_corrupt_json(tmp_path: Path):
    """load_history returns an empty dict (no crash) when the JSON is corrupt."""
    bad_file = tmp_path / "corrupt.json"
    bad_file.write_text("{invalid json!!!", encoding="utf-8")
    result = load_history(bad_file)
    assert result == {}


def test_load_history_valid(tmp_path: Path):
    """load_history returns the parsed dict for valid JSON."""
    data = {
        "Hotel Marvelous": {
            "last_price": 150,
            "min_seen": 120,
            "history": [
                {"timestamp": "2027-03-15T10:30:00", "price": 150}
            ],
        }
    }
    valid_file = tmp_path / "history.json"
    valid_file.write_text(json.dumps(data), encoding="utf-8")
    result = load_history(valid_file)
    assert result == data


# ---------------------------------------------------------------------------
# save_history
# ---------------------------------------------------------------------------

def test_save_history_creates_file(tmp_path: Path):
    """save_history creates the file (and parent dirs) and writes valid JSON."""
    target = tmp_path / "sub" / "dir" / "history.json"
    data = {"Hotel A": {"last_price": 100, "min_seen": 100, "history": []}}
    save_history(target, data)
    assert target.exists()
    assert json.loads(target.read_text(encoding="utf-8")) == data


def test_save_history_atomic_write(tmp_path: Path):
    """After save_history, the .tmp file should not remain on disk."""
    target = tmp_path / "history.json"
    save_history(target, {"x": 1})
    tmp_file = target.with_suffix(".tmp")
    assert not tmp_file.exists(), ".tmp file was not cleaned up"
    assert target.exists()


# ---------------------------------------------------------------------------
# update_hotel_history
# ---------------------------------------------------------------------------

def test_update_first_entry():
    """First entry for a hotel: is_new_low=True, previous_price=None."""
    history: dict = {}
    change = update_hotel_history(history, "Hotel Sunrise", 200)

    assert change == PriceChange(
        hotel_name="Hotel Sunrise",
        current_price=200,
        previous_price=None,
        min_seen=200,
        is_new_low=True,
        is_drop=False,
    )
    # Verify the history dict was updated in-place
    assert "Hotel Sunrise" in history
    assert history["Hotel Sunrise"]["last_price"] == 200
    assert len(history["Hotel Sunrise"]["history"]) == 1


def test_update_price_drop():
    """Price drops below last_price but not below min_seen: is_drop=True."""
    history = {
        "Hotel Drop": {
            "last_price": 300,
            "min_seen": 200,
            "history": [{"timestamp": "2027-01-01T00:00:00", "price": 300}],
        }
    }
    change = update_hotel_history(history, "Hotel Drop", 250)

    assert change.is_drop is True
    assert change.is_new_low is False
    assert change.previous_price == 300
    assert change.current_price == 250
    assert change.min_seen == 200


def test_update_price_rise():
    """Price rises: is_drop=False, is_new_low=False."""
    history = {
        "Hotel Rise": {
            "last_price": 100,
            "min_seen": 80,
            "history": [{"timestamp": "2027-01-01T00:00:00", "price": 100}],
        }
    }
    change = update_hotel_history(history, "Hotel Rise", 150)

    assert change.is_drop is False
    assert change.is_new_low is False
    assert change.previous_price == 100
    assert change.current_price == 150
    assert change.min_seen == 80


def test_update_new_all_time_low():
    """Price drops below min_seen: is_new_low=True."""
    history = {
        "Hotel Low": {
            "last_price": 200,
            "min_seen": 150,
            "history": [{"timestamp": "2027-01-01T00:00:00", "price": 200}],
        }
    }
    change = update_hotel_history(history, "Hotel Low", 100)

    assert change.is_new_low is True
    assert change.is_drop is True
    assert change.min_seen == 100
    assert history["Hotel Low"]["min_seen"] == 100


def test_update_same_price():
    """Same price as before: is_drop=False, is_new_low=False."""
    history = {
        "Hotel Same": {
            "last_price": 250,
            "min_seen": 250,
            "history": [{"timestamp": "2027-01-01T00:00:00", "price": 250}],
        }
    }
    change = update_hotel_history(history, "Hotel Same", 250)

    assert change.is_drop is False
    assert change.is_new_low is False
    assert change.previous_price == 250
    assert change.current_price == 250
    assert change.min_seen == 250
    assert len(history["Hotel Same"]["history"]) == 2
