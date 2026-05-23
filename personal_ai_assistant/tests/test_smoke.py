from __future__ import annotations

import importlib.util
import os
import unittest
from pathlib import Path
from unittest.mock import patch


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class SmokeTest(unittest.TestCase):
    def test_required_files_exist(self) -> None:
        required = [
            ".env.example",
            "requirements.txt",
            "README.md",
            "config.py",
            "main.py",
            "main_feishu.py",
            "bot/telegram_bot.py",
            "bot/handlers.py",
            "feishu/client.py",
            "feishu/webhook.py",
            "feishu/scheduler.py",
            "feishu/state.py",
            "llm/deepseek_client.py",
            "pusher/scheduler.py",
            "prompts/system_prompt.txt",
        ]
        for relative_path in required:
            with self.subTest(relative_path=relative_path):
                self.assertTrue((PROJECT_ROOT / relative_path).exists())

    def test_phase1_dependencies_are_installed(self) -> None:
        packages = [
            "telegram",
            "openai",
            "dotenv",
            "apscheduler",
            "pytz",
            "tenacity",
            "fastapi",
            "uvicorn",
            "httpx",
        ]
        missing = [name for name in packages if importlib.util.find_spec(name) is None]
        self.assertEqual(missing, [], f"Missing packages: {', '.join(missing)}")

    def test_push_time_parser(self) -> None:
        from pusher.scheduler import _parse_push_time

        self.assertEqual(_parse_push_time("08:00"), (8, 0))
        self.assertEqual(_parse_push_time("23:59"), (23, 59))
        with self.assertRaises(ValueError):
            _parse_push_time("25:00")
        with self.assertRaises(ValueError):
            _parse_push_time("bad")

    def test_settings_load_from_environment(self) -> None:
        from config import load_settings

        env = {
            "TELEGRAM_BOT_TOKEN": "telegram-token",
            "TELEGRAM_USER_ID": "123456",
            "DEEPSEEK_API_KEY": "deepseek-key",
            "DEEPSEEK_BASE_URL": "https://api.deepseek.com",
            "DEEPSEEK_MODEL": "deepseek-chat",
            "PUSH_TIME": "08:00",
            "TIMEZONE": "Asia/Shanghai",
        }
        with patch.dict(os.environ, env, clear=True):
            settings = load_settings()

        self.assertEqual(settings.telegram_bot_token, "telegram-token")
        self.assertEqual(settings.telegram_user_id, 123456)
        self.assertEqual(settings.deepseek_api_key, "deepseek-key")
        self.assertEqual(settings.push_time, "08:00")

    def test_feishu_settings_load_from_environment(self) -> None:
        from config import load_feishu_settings

        env = {
            "FEISHU_APP_ID": "cli_test",
            "FEISHU_APP_SECRET": "secret",
            "FEISHU_VERIFICATION_TOKEN": "verify-token",
            "DEEPSEEK_API_KEY": "deepseek-key",
            "PORT": "9000",
        }
        with patch.dict(os.environ, env, clear=True):
            settings = load_feishu_settings()

        self.assertEqual(settings.feishu_app_id, "cli_test")
        self.assertEqual(settings.feishu_app_secret, "secret")
        self.assertEqual(settings.feishu_verification_token, "verify-token")
        self.assertEqual(settings.deepseek_model, "deepseek-chat")
        self.assertEqual(settings.port, 9000)

    def test_feishu_extract_text(self) -> None:
        from feishu.webhook import FeishuWebhook

        message = {
            "message_type": "text",
            "content": '{"text":"你好"}',
        }
        self.assertEqual(FeishuWebhook._extract_text(message), "你好")
        self.assertIsNone(FeishuWebhook._extract_text({"message_type": "image"}))


if __name__ == "__main__":
    unittest.main()
