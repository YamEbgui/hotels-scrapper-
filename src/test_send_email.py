"""Script to verify Gmail SMTP email delivery from GitHub Actions or locally."""

import sys

from src.config import load_settings
from src.notifications.email import send_price_alert


def send_verification_email() -> None:
    settings = load_settings()
    print(f"Connecting to Gmail SMTP (smtp.gmail.com:465) as {settings.gmail_address}...")
    print(f"Sending test alert to {settings.alert_email}...")
    send_price_alert(
        hotel_name="[Verification Test] Hotel Example",
        current_price=950,
        previous_price=1200,
        genius_price=808,
        min_seen=950,
        hotel_url="https://www.booking.com/",
        currency=settings.search_params.currency,
        gmail_address=settings.gmail_address,
        app_password=settings.gmail_app_password,
        recipient=settings.alert_email,
    )
    print("SUCCESS: Verification email sent! Please check your inbox (and spam folder).")


if __name__ == "__main__":
    try:
        send_verification_email()
    except Exception as exc:
        print(f"FAILED: Could not send email: {type(exc).__name__}: {exc}", file=sys.stderr)
        sys.exit(1)
