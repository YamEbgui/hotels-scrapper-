"""Gmail SMTP email notifications for Booking.com Hotel Price Tracker.

Mirrors the notification pattern in job-scraper/src/notifications/email.py.
"""

import smtplib
from email.message import EmailMessage


def send_price_alert(
    hotel_name: str,
    current_price: int,
    previous_price: int | None,
    genius_price: int,
    min_seen: int,
    hotel_url: str,
    currency: str,
    gmail_address: str,
    app_password: str,
    recipient: str,
) -> None:
    """Send a price drop alert email via Gmail SMTP."""
    message = EmailMessage()
    message["Subject"] = f"🏨 Price drop: {hotel_name}"
    message["From"] = gmail_address
    message["To"] = recipient

    prev_str = f"{previous_price:,} {currency}" if previous_price is not None else "N/A (first check)"
    body = (
        f"Hotel Price Alert: {hotel_name}\n\n"
        f"Previous Price: {prev_str}\n"
        f"Current Price:  {current_price:,} {currency}\n"
        f"Genius Est.:    {genius_price:,} {currency}\n"
        f"All-Time Low:   {min_seen:,} {currency}\n\n"
        f"Book here:\n{hotel_url}"
    )
    message.set_content(body)

    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=20) as smtp:
        smtp.login(gmail_address, app_password)
        smtp.send_message(message)
