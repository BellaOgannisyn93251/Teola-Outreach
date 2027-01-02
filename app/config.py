
import os

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
ENV_FILE = ROOT / ".env"

load_dotenv(dotenv_path=ENV_FILE, override=True)


# Основные настройки приложения
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()

APP_BASE_URL = os.getenv(
    "APP_BASE_URL",
    "http://127.0.0.1:8001"
).strip().rstrip("/")

DASHBOARD_URL = os.getenv(
    "DASHBOARD_URL",
    "http://127.0.0.1:8001"
).strip().rstrip("/")

ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "").strip()


# Google OAuth
GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "").strip()
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET", "").strip()


# Gmail
GMAIL_SENDER_EMAIL = os.getenv("GMAIL_SENDER_EMAIL", "").strip()
GMAIL_REFRESH_TOKEN = os.getenv("GMAIL_REFRESH_TOKEN", "").strip()


# Yandex OAuth
YANDEX_CLIENT_ID = os.getenv("YANDEX_CLIENT_ID", "").strip()
YANDEX_CLIENT_SECRET = os.getenv("YANDEX_CLIENT_SECRET", "").strip()


# Безопасность cookies
COOKIE_SECURE = APP_BASE_URL.startswith("https://")
