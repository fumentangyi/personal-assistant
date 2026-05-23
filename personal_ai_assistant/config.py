from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    telegram_bot_token: str
    telegram_user_id: int
    deepseek_api_key: str
    deepseek_base_url: str
    deepseek_model: str
    push_time: str
    timezone: str


@dataclass(frozen=True)
class FeishuSettings:
    feishu_app_id: str
    feishu_app_secret: str
    feishu_verification_token: str
    deepseek_api_key: str
    deepseek_base_url: str
    deepseek_model: str
    push_time: str
    timezone: str
    host: str
    port: int


def load_settings() -> Settings:
    load_dotenv()

    token = _required("TELEGRAM_BOT_TOKEN")
    user_id_raw = _required("TELEGRAM_USER_ID")
    api_key = _required("DEEPSEEK_API_KEY")

    try:
        user_id = int(user_id_raw)
    except ValueError as exc:
        raise ValueError("TELEGRAM_USER_ID must be a numeric Telegram user id.") from exc

    return Settings(
        telegram_bot_token=token,
        telegram_user_id=user_id,
        deepseek_api_key=api_key,
        deepseek_base_url=os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
        deepseek_model=os.getenv("DEEPSEEK_MODEL", "deepseek-chat"),
        push_time=os.getenv("PUSH_TIME", "08:00"),
        timezone=os.getenv("TIMEZONE", "Asia/Shanghai"),
    )


def load_feishu_settings() -> FeishuSettings:
    load_dotenv()

    port_raw = os.getenv("PORT", "8000")
    try:
        port = int(port_raw)
    except ValueError as exc:
        raise ValueError("PORT must be a number.") from exc

    return FeishuSettings(
        feishu_app_id=_required("FEISHU_APP_ID"),
        feishu_app_secret=_required("FEISHU_APP_SECRET"),
        feishu_verification_token=_required("FEISHU_VERIFICATION_TOKEN"),
        deepseek_api_key=_required("DEEPSEEK_API_KEY"),
        deepseek_base_url=os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
        deepseek_model=os.getenv("DEEPSEEK_MODEL", "deepseek-chat"),
        push_time=os.getenv("PUSH_TIME", "08:00"),
        timezone=os.getenv("TIMEZONE", "Asia/Shanghai"),
        host=os.getenv("HOST", "0.0.0.0"),
        port=port,
    )


def _required(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value
