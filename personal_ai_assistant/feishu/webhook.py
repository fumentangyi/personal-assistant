from __future__ import annotations

import json
import logging
from typing import Any

from fastapi import APIRouter, BackgroundTasks, HTTPException, Request

from feishu.client import FeishuClient
from feishu.state import FeishuState
from llm.deepseek_client import DeepSeekClient

logger = logging.getLogger(__name__)


class FeishuWebhook:
    def __init__(
        self,
        verification_token: str,
        feishu: FeishuClient,
        llm: DeepSeekClient,
        state: FeishuState,
    ) -> None:
        self.router = APIRouter()
        self._verification_token = verification_token
        self._feishu = feishu
        self._llm = llm
        self._state = state
        self.router.add_api_route("/feishu/events", self.handle_event, methods=["POST"])

    async def handle_event(self, request: Request, background_tasks: BackgroundTasks) -> dict[str, Any]:
        payload = await request.json()

        if payload.get("type") == "url_verification":
            self._verify_legacy_token(payload.get("token"))
            return {"challenge": payload.get("challenge")}

        header = payload.get("header", {})
        self._verify_event_token(header.get("token"))

        event_type = header.get("event_type")
        if event_type != "im.message.receive_v1":
            return {"code": 0, "msg": "ignored"}

        event = payload.get("event", {})
        message = event.get("message", {})
        chat_id = message.get("chat_id")
        text = self._extract_text(message)
        if not chat_id or not text:
            return {"code": 0, "msg": "ignored"}

        self._state.save_last_chat_id(chat_id)
        background_tasks.add_task(self._reply_to_chat, chat_id, text)
        return {"code": 0, "msg": "ok"}

    async def _reply_to_chat(self, chat_id: str, text: str) -> None:
        try:
            reply = await self._llm.reply(text)
        except Exception:
            logger.exception("DeepSeek reply failed")
            reply = "DeepSeek 调用失败了。请检查 API Key 或稍后再试。"

        try:
            await self._feishu.send_text_to_chat(chat_id, reply)
        except Exception:
            logger.exception("Feishu send reply failed")

    def _verify_legacy_token(self, token: str | None) -> None:
        if token != self._verification_token:
            raise HTTPException(status_code=403, detail="Invalid Feishu verification token.")

    def _verify_event_token(self, token: str | None) -> None:
        if token != self._verification_token:
            raise HTTPException(status_code=403, detail="Invalid Feishu event token.")

    @staticmethod
    def _extract_text(message: dict[str, Any]) -> str | None:
        if message.get("message_type") != "text":
            return None
        raw_content = message.get("content", "")
        try:
            content = json.loads(raw_content)
        except json.JSONDecodeError:
            return None
        text = content.get("text", "")
        return text.strip() or None
