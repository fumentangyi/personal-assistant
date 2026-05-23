from __future__ import annotations

import logging

import pytz
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from feishu.client import FeishuClient
from feishu.state import FeishuState
from pusher.scheduler import DAILY_PLACEHOLDER, _parse_push_time

logger = logging.getLogger(__name__)


def create_feishu_scheduler(
    feishu: FeishuClient,
    state: FeishuState,
    push_time: str,
    timezone: str,
) -> AsyncIOScheduler:
    hour, minute = _parse_push_time(push_time)
    scheduler = AsyncIOScheduler(timezone=pytz.timezone(timezone))
    scheduler.add_job(
        send_daily_placeholder,
        trigger="cron",
        hour=hour,
        minute=minute,
        args=[feishu, state],
        id="feishu_daily_placeholder_push",
        replace_existing=True,
    )
    return scheduler


async def send_daily_placeholder(feishu: FeishuClient, state: FeishuState) -> None:
    chat_id = state.load_last_chat_id()
    if not chat_id:
        logger.info("Skip Feishu daily push: no chat id recorded yet.")
        return
    await feishu.send_text_to_chat(chat_id, DAILY_PLACEHOLDER)
