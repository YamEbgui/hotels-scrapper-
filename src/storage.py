"""JSON-based price history storage for Booking.com Hotel Price Tracker."""

import json
import logging
import os
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)


@dataclass
class PriceChange:
    hotel_name: str
    current_price: int
    previous_price: int | None  # None if first measurement
    min_seen: int
    is_new_low: bool
    is_drop: bool


def load_history(path: Path) -> dict:
    """Load price history from a JSON file.

    Returns empty dict if file doesn't exist or JSON is corrupt.
    """
    if not path.exists():
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, ValueError) as e:
        logger.warning("Corrupt JSON in %s: %s", path, e)
        return {}


def save_history(path: Path, data: dict) -> None:
    """Atomically save price history to a JSON file.

    Writes to a temporary file first, then replaces the target file.
    Creates parent directories if needed.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(".tmp")
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")
    os.replace(tmp_path, path)


def update_hotel_history(history: dict, hotel_name: str, price: int) -> PriceChange:
    """Update price history for a hotel and return a PriceChange summary.

    If the hotel is new, creates its entry. Otherwise compares against
    last_price and min_seen to determine drops and new lows.
    """
    entry = history.get(hotel_name)

    if entry is None:
        history[hotel_name] = {
            "last_price": price,
            "min_seen": price,
            "history": [
                {"timestamp": datetime.now().isoformat(), "price": price}
            ],
        }
        return PriceChange(
            hotel_name=hotel_name,
            current_price=price,
            previous_price=None,
            min_seen=price,
            is_new_low=True,
            is_drop=False,
        )

    previous_price = entry["last_price"]
    is_drop = price < previous_price
    new_min = min(price, entry["min_seen"])
    is_new_low = price < entry["min_seen"]

    entry["history"].append(
        {"timestamp": datetime.now().isoformat(), "price": price}
    )
    entry["last_price"] = price
    entry["min_seen"] = new_min

    return PriceChange(
        hotel_name=hotel_name,
        current_price=price,
        previous_price=previous_price,
        min_seen=new_min,
        is_new_low=is_new_low,
        is_drop=is_drop,
    )
