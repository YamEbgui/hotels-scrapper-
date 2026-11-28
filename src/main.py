"""Main orchestrator for Booking.com Hotel Price Tracker."""

import argparse
import logging
import random
import time
from logging.handlers import RotatingFileHandler
from pathlib import Path

from playwright.sync_api import sync_playwright

from src.config import BASE_DIR, HISTORY_PATH, load_settings
from src.notifications.email import send_price_alert
from src.scraper import (
    build_hotel_url,
    calculate_genius_price,
    create_browser_context,
    scrape_hotel_price,
)
from src.storage import load_history, save_history, update_hotel_history

LOG_DIR = BASE_DIR / "logs"
LOG_FILE = LOG_DIR / "tracker.log"


def setup_logging() -> None:
    """Configure console (INFO) and rotating file (DEBUG) logging."""
    LOG_DIR.mkdir(parents=True, exist_ok=True)

    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)

    formatter = logging.Formatter(
        "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)

    file_handler = RotatingFileHandler(
        LOG_FILE, maxBytes=5 * 1024 * 1024, backupCount=3, encoding="utf-8"
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)

    root_logger.addHandler(console_handler)
    root_logger.addHandler(file_handler)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Booking.com Hotel Price Tracker")
    parser.add_argument(
        "--jitter",
        action="store_true",
        help="Sleep a random 0-120s before starting (useful for cron).",
    )
    return parser.parse_args()


def main() -> None:
    setup_logging()
    logger = logging.getLogger(__name__)
    args = parse_args()

    if args.jitter:
        delay = random.uniform(0, 120)
        logger.info("Startup jitter: sleeping %.1fs...", delay)
        time.sleep(delay)

    settings = load_settings()
    history = load_history(HISTORY_PATH)

    if not settings.hotels:
        logger.warning("No hotels configured in config/hotels.json. Exiting.")
        return

    checked = 0
    succeeded = 0
    failed = 0
    drops_detected = 0

    browser = None
    try:
        with sync_playwright() as p:
            browser, context = create_browser_context(p, headless=settings.headless)
            total = len(settings.hotels)

            for idx, hotel in enumerate(settings.hotels):
                checked += 1
                hotel_url = build_hotel_url(
                    base_url=hotel.url,
                    checkin=settings.search_params.checkin,
                    checkout=settings.search_params.checkout,
                    adults=settings.search_params.adults,
                    rooms=settings.search_params.rooms,
                    currency=settings.search_params.currency,
                )

                logger.info("[%d/%d] Checking %s...", idx + 1, total, hotel.name)
                try:
                    price = scrape_hotel_price(context, hotel_url)
                    if price is None:
                        logger.warning("No price available for %s", hotel.name)
                        failed += 1
                    else:
                        succeeded += 1
                        change = update_hotel_history(history, hotel.name, price)
                        genius_price = calculate_genius_price(price, settings.genius_discount)

                        logger.info(
                            "%s: %d %s (Genius est: %d %s, Min seen: %d %s)",
                            hotel.name,
                            price,
                            settings.search_params.currency,
                            genius_price,
                            settings.search_params.currency,
                            change.min_seen,
                            settings.search_params.currency,
                        )

                        hit_target = (
                            hotel.target_price is not None and price <= hotel.target_price
                        )
                        if change.is_drop or hit_target:
                            drops_detected += 1
                            logger.info("Price alert triggered for %s!", hotel.name)
                            try:
                                send_price_alert(
                                    hotel_name=hotel.name,
                                    current_price=change.current_price,
                                    previous_price=change.previous_price,
                                    genius_price=genius_price,
                                    min_seen=change.min_seen,
                                    hotel_url=hotel_url,
                                    currency=settings.search_params.currency,
                                    gmail_address=settings.gmail_address,
                                    app_password=settings.gmail_app_password,
                                    recipient=settings.alert_email,
                                )
                                logger.info("Alert email sent for %s", hotel.name)
                            except Exception as exc:
                                # Keep running and save history; don't print secrets.
                                logger.error(
                                    "Email alert failed for %s: %s",
                                    hotel.name,
                                    type(exc).__name__,
                                )
                except Exception as exc:
                    failed += 1
                    logger.error("Unexpected error checking %s: %s", hotel.name, exc)

                if idx < total - 1:
                    delay = random.uniform(settings.min_delay, settings.max_delay)
                    logger.debug("Sleeping %.1fs before next hotel...", delay)
                    time.sleep(delay)
    finally:
        if browser is not None:
            try:
                browser.close()
            except Exception:
                pass
        save_history(HISTORY_PATH, history)
        logger.info(
            "Run complete: %d checked, %d succeeded, %d failed, %d price alerts.",
            checked,
            succeeded,
            failed,
            drops_detected,
        )


if __name__ == "__main__":
    main()
