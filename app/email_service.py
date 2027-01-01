from html import escape
from email.message import EmailMessage
from email.utils import formataddr
import base64

import requests

from app.config import (
    GOOGLE_CLIENT_ID,
    GOOGLE_CLIENT_SECRET,
    GMAIL_SENDER_EMAIL,
    GMAIL_REFRESH_TOKEN,
)


def send_verification_email(
    to_email: str,
    first_name: str,
    verification_url: str
):
    if not all([
        GOOGLE_CLIENT_ID,
        GOOGLE_CLIENT_SECRET,
        GMAIL_SENDER_EMAIL,
        GMAIL_REFRESH_TOKEN,
    ]):
        raise RuntimeError(
            "Не настроены параметры Gmail в файле .env"
        )

    token_response = requests.post(
        "https://oauth2.googleapis.com/token",
        data={
            "client_id": GOOGLE_CLIENT_ID,
            "client_secret": GOOGLE_CLIENT_SECRET,
            "refresh_token": GMAIL_REFRESH_TOKEN,
            "grant_type": "refresh_token",
        },
        timeout=20,
    )
    token_response.raise_for_status()
    access_token = token_response.json()["access_token"]

    safe_name = escape(first_name)
    safe_url = escape(verification_url, quote=True)

    message = EmailMessage()
    message["To"] = to_email
    message["From"] = formataddr(
        ("Teola Outreach", GMAIL_SENDER_EMAIL)
    )
    message["Subject"] = "Подтверждение почты — Teola Outreach"

    message.set_content(
        f"Привет, {first_name}!\n\n"
        "Чтобы подтвердить почту, открой ссылку:\n"
        f"{verification_url}\n\n"
        "Ссылка действует 24 часа."
    )

    message.add_alternative(
        f"""
        <div style="font-family: Arial, sans-serif; max-width: 560px;
                    margin: 0 auto; color: #222;">
            <h2>Добро пожаловать в Teola Outreach!</h2>
            <p>Привет, {safe_name}!</p>
            <p>Чтобы подтвердить свою почту и завершить регистрацию,
            нажми на кнопку ниже.</p>
            <p style="margin: 28px 0;">
                <a href="{safe_url}"
                   style="background: #d69a45; color: #111;
                          padding: 14px 24px; text-decoration: none;
                          border-radius: 8px; font-weight: bold;">
                    Подтвердить почту
                </a>
            </p>
            <p>Ссылка действует 24 часа.</p>
            <p>Если ты не регистрировался(-ась), просто проигнорируй
            это письмо.</p>
            <p style="color: #888; font-size: 12px;">
                Teola Outreach
            </p>
        </div>
        """,
        subtype="html",
    )

    encoded_message = base64.urlsafe_b64encode(
        message.as_bytes()
    ).decode("utf-8")

    response = requests.post(
        "https://gmail.googleapis.com/gmail/v1/users/me/messages/send",
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        },
        json={"raw": encoded_message},
        timeout=20,
    )
    response.raise_for_status()

    return response.json()