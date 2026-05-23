from __future__ import annotations

import logging

from telegram import Update
from telegram.ext import ContextTypes

from llm.deepseek_client import DeepSeekClient

logger = logging.getLogger(__name__)


class BotHandlers:
    def __init__(self, llm: DeepSeekClient, allowed_user_id: int) -> None:
        self._llm = llm
        self._allowed_user_id = allowed_user_id

    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        if not await self._is_allowed(update):
            return
        if update.message:
            await update.message.reply_text("我在。Phase 1 已启动，你可以直接发消息给我。")

    async def handle_text(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        if not await self._is_allowed(update):
            return
        if not update.message or not update.message.text:
            return

        text = update.message.text.strip()
        if not text:
            return

        try:
            reply = await self._llm.reply(text)
        except Exception:
            logger.exception("DeepSeek reply failed")
            reply = "这次调用 DeepSeek 失败了。你可以稍后再试，或检查 API Key 和网络。"

        await update.message.reply_text(reply)

    async def _is_allowed(self, update: Update) -> bool:
        user = update.effective_user
        if user and user.id == self._allowed_user_id:
            return True

        logger.warning("Rejected message from unauthorized user: %s", user.id if user else None)
        if update.message:
            await update.message.reply_text("这个 bot 当前只允许主人使用。")
        return False
