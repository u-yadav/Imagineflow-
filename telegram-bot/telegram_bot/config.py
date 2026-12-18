from dataclasses import dataclass
import os
from urllib.parse import urlsplit


def _is_https_url(value: str) -> bool:
    try:
        parsed = urlsplit(value)
        return parsed.scheme == "https" and bool(parsed.netloc)
    except ValueError:
        return False


@dataclass(frozen=True)
class Settings:
    bot_token: str
    admin_id: int
    mini_app_url: str
    webhook_url: str
    webhook_secret: str
    webhook_path: str
    port: int
    firebase_credentials: str

    @classmethod
    def from_env(cls) -> "Settings":
        bot_token = os.getenv("BOT_TOKEN", "").strip()
        if not bot_token:
            raise ValueError("BOT_TOKEN must be set.")

        try:
            admin_id = int(os.getenv("ADMIN_ID", "0"))
            port = int(os.getenv("PORT", "8080"))
        except ValueError as exc:
            raise ValueError("ADMIN_ID and PORT must be integers.") from exc
        if admin_id <= 0:
            raise ValueError("ADMIN_ID must be a positive Telegram user ID.")
        if not 1 <= port <= 65535:
            raise ValueError("PORT must be between 1 and 65535.")

        webhook_url = os.getenv("WEBHOOK_URL", "").strip().rstrip("/")
        if not _is_https_url(webhook_url):
            raise ValueError("WEBHOOK_URL must be the public HTTPS Cloud Run URL.")

        webhook_path = os.getenv("WEBHOOK_PATH", "webhook").strip().strip("/")
        if not webhook_path or "/" in webhook_path:
            raise ValueError("WEBHOOK_PATH must be a non-empty path segment.")

        mini_app_url = os.getenv(
            "MINI_APP_URL", "https://u-yadav.github.io/Imagineflow-/"
        ).strip()
        if not _is_https_url(mini_app_url):
            raise ValueError("MINI_APP_URL must be an HTTPS URL.")

        webhook_secret = os.getenv("WEBHOOK_SECRET", "").strip()
        allowed_secret_characters = (
            "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-"
        )
        if webhook_secret and (
            len(webhook_secret) > 256
            or any(char not in allowed_secret_characters for char in webhook_secret)
        ):
            raise ValueError(
                "WEBHOOK_SECRET must be at most 256 characters and contain only "
                "letters, digits, underscores, or hyphens."
            )

        return cls(
            bot_token=bot_token,
            admin_id=admin_id,
            mini_app_url=mini_app_url,
            webhook_url=webhook_url,
            webhook_secret=webhook_secret,
            webhook_path=webhook_path,
            port=port,
            firebase_credentials=os.getenv("FIREBASE_CREDENTIALS", "").strip(),
        )
