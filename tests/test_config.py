import json
import pytest

from src.config import load_settings


def test_load_settings_missing_env_raises(tmp_path):
    hotels_file = tmp_path / "hotels.json"
    hotels_file.write_text(
        json.dumps(
            {
                "search_params": {"checkin": "2027-03-15", "checkout": "2027-03-18"},
                "hotels": [],
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(RuntimeError, match="GMAIL_ADDRESS"):
        load_settings(env={"HOTELS_JSON_PATH": str(hotels_file)})


def test_load_settings_valid(tmp_path):
    hotels_file = tmp_path / "hotels.json"
    hotels_file.write_text(
        json.dumps(
            {
                "search_params": {
                    "checkin": "2027-03-15",
                    "checkout": "2027-03-18",
                    "adults": 2,
                    "rooms": 1,
                    "currency": "ILS",
                },
                "hotels": [
                    {
                        "name": "Hotel One",
                        "url": "https://www.booking.com/hotel/il/one.html",
                        "target_price": 900,
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    settings = load_settings(
        env={
            "GMAIL_ADDRESS": "sender@gmail.com",
            "GMAIL_APP_PASSWORD": "app-password",
            "ALERT_EMAIL": "dest@gmail.com",
            "GENIUS_DISCOUNT": "0.15",
            "HEADLESS": "false",
            "HOTELS_JSON_PATH": str(hotels_file),
        }
    )

    assert settings.gmail_address == "sender@gmail.com"
    assert settings.alert_email == "dest@gmail.com"
    assert settings.genius_discount == 0.15
    assert settings.headless is False
    assert settings.search_params.currency == "ILS"
    assert len(settings.hotels) == 1
    assert settings.hotels[0].name == "Hotel One"
    assert settings.hotels[0].target_price == 900
