from unittest.mock import MagicMock, patch
import pytest

from src.notifications.email import send_price_alert


@patch("smtplib.SMTP_SSL")
def test_send_price_alert_success(mock_smtp_cls):
    mock_smtp_instance = MagicMock()
    mock_smtp_cls.return_value.__enter__.return_value = mock_smtp_instance

    send_price_alert(
        hotel_name="Hotel Marques",
        current_price=950,
        previous_price=1200,
        genius_price=808,
        min_seen=950,
        hotel_url="https://www.booking.com/hotel/il/marques.html",
        currency="ILS",
        gmail_address="sender@gmail.com",
        app_password="secretpassword",
        recipient="alerts@gmail.com",
    )

    mock_smtp_cls.assert_called_once_with("smtp.gmail.com", 465, timeout=20)
    mock_smtp_instance.login.assert_called_once_with("sender@gmail.com", "secretpassword")
    mock_smtp_instance.send_message.assert_called_once()

    sent_message = mock_smtp_instance.send_message.call_args[0][0]
    assert sent_message["Subject"] == "🏨 Price drop: Hotel Marques"
    assert sent_message["From"] == "sender@gmail.com"
    assert sent_message["To"] == "alerts@gmail.com"

    content = sent_message.get_content()
    assert "Hotel Marques" in content
    assert "950" in content
    assert "1,200" in content
    assert "808" in content
    assert "https://www.booking.com/hotel/il/marques.html" in content


@patch("smtplib.SMTP_SSL")
def test_send_price_alert_raises_on_failure(mock_smtp_cls):
    mock_smtp_cls.side_effect = ConnectionRefusedError("SMTP server down")

    with pytest.raises(ConnectionRefusedError):
        send_price_alert(
            hotel_name="Hotel Marques",
            current_price=950,
            previous_price=1200,
            genius_price=808,
            min_seen=950,
            hotel_url="https://www.booking.com/hotel/il/marques.html",
            currency="ILS",
            gmail_address="sender@gmail.com",
            app_password="wrong",
            recipient="alerts@gmail.com",
        )


@patch("src.test_send_email.send_price_alert")
@patch("src.test_send_email.load_settings")
def test_send_verification_email_script(mock_load, mock_send):
    from src.config import SearchParams, Settings
    from src.test_send_email import send_verification_email

    mock_load.return_value = Settings(
        gmail_address="sender@gmail.com",
        gmail_app_password="pass",
        alert_email="recipient@gmail.com",
        genius_discount=0.15,
        headless=True,
        min_delay=6.0,
        max_delay=15.0,
        search_params=SearchParams(checkin="2027-03-15", checkout="2027-03-18", currency="ILS"),
        hotels=[],
    )

    send_verification_email()
    assert mock_send.called
    assert "Verification Test" in mock_send.call_args[1]["hotel_name"]
