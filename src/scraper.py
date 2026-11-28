"""URL utilities, price parsing, and Playwright scraping engine for Booking.com."""

from __future__ import annotations

import logging
import re
from typing import TYPE_CHECKING
from urllib.parse import urlencode, urlsplit, urlunsplit

if TYPE_CHECKING:
    from playwright.sync_api import Browser, BrowserContext, Page, Playwright

logger = logging.getLogger(__name__)

# Ordered list of CSS selectors for room price extraction on Booking.com.
# Booking.com frequently updates its DOM; maintain these selectors in order of specificity.
PRICE_SELECTORS: list[str] = [
    # Main room table price display (standard Booking.com room table)
    ".hprt-price-price .prco-valign-middle-helper",
    # Alternative room table price span
    ".bui-price-display__value",
    # Newer React/data-testid room price elements
    '[data-testid="price-and-discounted-price"]',
    # Fallback price display in room availability block
    ".prco-text-nowrap-helper",
]

# Selectors for cookie consent and sign-in popups
POPUP_DISMISS_SELECTORS: list[str] = [
    # Cookie consent "Accept" / "Decline" buttons
    "#onetrust-accept-btn-handler",
    'button[data-testid="cookie-banner-accept"]',
    # Sign-in / Genius modal close button
    'button[aria-label="Dismiss sign-in info."]',
    'button[aria-label="Close"]',
]

# Phrases or selectors indicating no rooms are available
NO_AVAILABILITY_SELECTORS: list[str] = [
    "#no_availability_msg",
    '[data-testid="no-availability-message"]',
    ".no_availability_msg",
]

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)


def build_hotel_url(
    base_url: str,
    checkin: str,
    checkout: str,
    adults: int,
    rooms: int,
    currency: str,
) -> str:
    """Build a clean Booking.com hotel URL with the specified search parameters.

    Takes a Booking.com hotel URL, strips **all** existing query parameters,
    and appends the provided check-in/check-out dates, number of adults,
    rooms, and selected currency.
    """
    parts = urlsplit(base_url)
    new_query = urlencode(
        {
            "checkin": checkin,
            "checkout": checkout,
            "group_adults": adults,
            "no_rooms": rooms,
            "selected_currency": currency,
        }
    )
    return urlunsplit((parts.scheme, parts.netloc, parts.path, new_query, ""))


def parse_price(raw_text: str | None) -> int | None:
    """Extract an integer price from a raw DOM text string.

    Strips every non-digit character and returns the remaining digits as an
    ``int``. Returns ``None`` when the input is ``None``, empty, or contains
    no digits at all.
    """
    if not raw_text:
        return None
    digits = re.sub(r"\D", "", raw_text)
    return int(digits) if digits else None


def calculate_genius_price(price: int, discount: float) -> int:
    """Calculate the discounted Genius price."""
    return round(price * (1 - discount))


def create_browser_context(
    playwright: Playwright,
    headless: bool = True,
) -> tuple[Browser, BrowserContext]:
    """Launch Chromium with stealth settings and return (browser, context)."""
    launch_args = [
        "--disable-blink-features=AutomationControlled",
        "--no-sandbox",
    ]
    browser = playwright.chromium.launch(
        headless=headless,
        args=launch_args,
    )
    context = browser.new_context(
        user_agent=USER_AGENT,
        viewport={"width": 1920, "height": 1080},
        locale="en-US",
    )
    # Hide navigator.webdriver to reduce bot detection
    context.add_init_script(
        "Object.defineProperty(navigator, 'webdriver', {get: () => undefined});"
    )
    return browser, context


def dismiss_popups(page: Page) -> None:
    """Attempt to close cookie banners or sign-in modals if present."""
    for selector in POPUP_DISMISS_SELECTORS:
        try:
            locator = page.locator(selector).first
            if locator.is_visible(timeout=1500):
                locator.click(timeout=2000)
                logger.debug("Dismissed popup using selector: %s", selector)
        except Exception:
            continue


def _has_no_availability(page: Page) -> bool:
    """Check if the page displays a no-availability message."""
    for selector in NO_AVAILABILITY_SELECTORS:
        try:
            if page.locator(selector).first.is_visible(timeout=1000):
                return True
        except Exception:
            continue
    return False


def _extract_min_price_from_page(page: Page) -> int | None:
    """Try each selector in PRICE_SELECTORS and return the minimum parsed price."""
    for selector in PRICE_SELECTORS:
        try:
            elements = page.locator(selector).all()
            if not elements:
                continue
            prices: list[int] = []
            for el in elements:
                raw = el.inner_text(timeout=2000)
                parsed = parse_price(raw)
                if parsed is not None and parsed > 0:
                    prices.append(parsed)
            if prices:
                logger.debug("Extracted %d prices using selector: %s", len(prices), selector)
                return min(prices)
        except Exception as exc:
            logger.debug("Selector %s failed: %s", selector, exc)
            continue
    return None


def scrape_hotel_price(
    context: BrowserContext,
    url: str,
    timeout_ms: int = 30000,
) -> int | None:
    """Navigate to a Booking.com hotel URL and return the lowest room price.

    Retries once with a fresh page on transient failures. Returns ``None`` if
    no rooms are available or price extraction fails.
    """
    for attempt in range(1, 3):
        page = context.new_page()
        try:
            logger.debug("Attempt %d: navigating to %s", attempt, url)
            page.goto(url, wait_until="domcontentloaded", timeout=timeout_ms)
            page.wait_for_timeout(2500)
            dismiss_popups(page)

            if _has_no_availability(page):
                logger.info("No availability found for %s", url)
                return None

            price = _extract_min_price_from_page(page)
            if price is not None:
                return price

            logger.warning("Attempt %d: no prices matched selectors for %s", attempt, url)
        except Exception as exc:
            logger.warning("Attempt %d failed for %s: %s", attempt, url, exc)
        finally:
            page.close()

    return None
