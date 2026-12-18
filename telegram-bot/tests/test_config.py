import os
import unittest
from unittest.mock import patch

from telegram_bot.config import Settings


class SettingsTests(unittest.TestCase):
    def test_reads_required_and_default_settings(self):
        env = {
            "BOT_TOKEN": "test-token",
            "ADMIN_ID": "12345",
            "WEBHOOK_URL": "https://example.run.app/",
        }
        with patch.dict(os.environ, env, clear=True):
            settings = Settings.from_env()

        self.assertEqual(settings.admin_id, 12345)
        self.assertEqual(settings.webhook_url, "https://example.run.app")
        self.assertEqual(settings.port, 8080)
        self.assertEqual(settings.webhook_path, "webhook")
        self.assertEqual(settings.webhook_secret, "")

    def test_requires_https_webhook_url(self):
        env = {"BOT_TOKEN": "test-token", "ADMIN_ID": "12345", "WEBHOOK_URL": "http://example.test"}
        with patch.dict(os.environ, env, clear=True):
            with self.assertRaisesRegex(ValueError, "WEBHOOK_URL must be"):
                Settings.from_env()

    def test_rejects_non_numeric_admin_id(self):
        env = {
            "BOT_TOKEN": "test-token",
            "ADMIN_ID": "admin",
            "WEBHOOK_URL": "https://example.run.app",
        }
        with patch.dict(os.environ, env, clear=True):
            with self.assertRaisesRegex(ValueError, "must be integers"):
                Settings.from_env()

    def test_rejects_invalid_webhook_secret_characters(self):
        env = {
            "BOT_TOKEN": "test-token",
            "ADMIN_ID": "12345",
            "WEBHOOK_URL": "https://example.run.app",
            "WEBHOOK_SECRET": "not a valid secret",
        }
        with patch.dict(os.environ, env, clear=True):
            with self.assertRaisesRegex(ValueError, "WEBHOOK_SECRET must be"):
                Settings.from_env()


if __name__ == "__main__":
    unittest.main()
