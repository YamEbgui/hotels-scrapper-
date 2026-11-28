"""Configuration loader and validation.

Follows the same pattern as job-scraper/src/config.py:
frozen Settings dataclass, env var mapping, RuntimeError on missing vars.
"""

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Mapping

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
HOTELS_JSON_PATH = BASE_DIR / "config" / "hotels.json"
HISTORY_PATH = BASE_DIR / "data" / "prices_history.json"


@dataclass(frozen=True)
class Hotel:
    name: str
    url: str
    target_price: int | None = None


@dataclass(frozen=True)
class SearchParams:
    checkin: str
    checkout: str
    adults: int = 2
    rooms: int = 1
    currency: str = "ILS"


@dataclass(frozen=True)
class Settings:
    gmail_address: str
    gmail_app_password: str
    alert_email: str
    genius_discount: float
    headless: bool
    min_delay: float
    max_delay: float
    search_params: SearchParams = field(default_factory=lambda: SearchParams(checkin="", checkout=""))
    hotels: list[Hotel] = field(default_factory=list)


def load_settings(env: Mapping[str, str] | None = None) -> Settings:
    """Load settings from environment variables and hotels.json.

    Args:
        env: Optional mapping to use instead of os.environ (for testing).

    Returns:
        A validated Settings instance.

    Raises:
        RuntimeError: If required environment variables are missing.
        FileNotFoundError: If hotels.json doesn't exist.
        json.JSONDecodeError: If hotels.json is malformed.
    """
    source = os.environ if env is None else env

    # --- Required env vars ---
    required_env = {
        "gmail_address": "GMAIL_ADDRESS",
        "gmail_app_password": "GMAIL_APP_PASSWORD",
        "alert_email": "ALERT_EMAIL",
    }
    values = {key: source.get(env_var, "") for key, env_var in required_env.items()}
    missing = [env_var for key, env_var in required_env.items() if not values[key]]
    if missing:
        raise RuntimeError(f"Missing required configuration: {', '.join(missing)}")

    # --- Optional env vars with defaults ---
    genius_discount = float(source.get("GENIUS_DISCOUNT", "0.15"))
    headless = source.get("HEADLESS", "true").lower() in ("true", "1", "yes")
    min_delay = float(source.get("MIN_DELAY", "6"))
    max_delay = float(source.get("MAX_DELAY", "15"))

    # --- Load hotels.json ---
    hotels_path = Path(source.get("HOTELS_JSON_PATH", str(HOTELS_JSON_PATH)))
    with open(hotels_path, "r", encoding="utf-8") as f:
        hotels_data = json.load(f)

    search_raw = hotels_data.get("search_params", {})
    search_params = SearchParams(
        checkin=search_raw["checkin"],
        checkout=search_raw["checkout"],
        adults=search_raw.get("adults", 2),
        rooms=search_raw.get("rooms", 1),
        currency=search_raw.get("currency", "ILS"),
    )

    hotels = [
        Hotel(
            name=h["name"],
            url=h["url"],
            target_price=h.get("target_price"),
        )
        for h in hotels_data.get("hotels", [])
    ]

    return Settings(
        gmail_address=values["gmail_address"],
        gmail_app_password=values["gmail_app_password"],
        alert_email=values["alert_email"],
        genius_discount=genius_discount,
        headless=headless,
        min_delay=min_delay,
        max_delay=max_delay,
        search_params=search_params,
        hotels=hotels,
    )
