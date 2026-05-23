from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

import pytz

if TYPE_CHECKING:
    from apscheduler.schedulers.asyncio import AsyncIOScheduler
    from telegram.ext import Application

logger = logging.getLogger(__name__)

DAILY_PLACEHOLDER = (
    "早上好。这是来自你的个人 AI 助手的每日推送"
    "（占位消息，Phase 2 将替换为实际内容）。"
)


def create_scheduler(app: "Application", user_id: int, push_time: str, timezone: str) -> "AsyncIOScheduler":
    from apscheduler.schedulers.asyncio import AsyncIOScheduler

    tz = pytz.timezone(timezone)
    hour, minute = _parse_push_time(push_time)
    scheduler = AsyncIOScheduler(timezone=tz)
    scheduler.add_job(
        send_daily_placeholder,
        trigger="cron",
        hour=hour,
        minute=minute,
        args=[app, user_id],
        id="daily_placeholder_push",
        replace_existing=True,
    )
    return scheduler


async def send_daily_placeholder(app: Any, user_id: int) -> None:
    try:
        await app.bot.send_message(chat_id=user_id, text=DAILY_PLACEHOLDER)
        logger.info("Daily placeholder push sent to %s", user_id)
    except Exception:
        logger.exception("Failed to send daily placeholder push")


def _parse_push_time(value: str) -> tuple[int, int]:
    try:
        hour_raw, minute_raw = value.split(":", 1)
        hour = int(hour_raw)
        minute = int(minute_raw)
    except ValueError as exc:
        raise ValueError("PUSH_TIME must use HH:MM format, for example 08:00.") from exc

    if not 0 <= hour <= 23 or not 0 <= minute <= 59:
        raise ValueError("PUSH_TIME must be a valid 24-hour time.")
    return hour, minute
