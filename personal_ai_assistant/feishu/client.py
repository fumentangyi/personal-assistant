from __future__ import annotations

import json
import time
from dataclasses import dataclass

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential


@dataclass
class TenantToken:
    value: str
    expires_at: float


class FeishuClient:
    def __init__(self, app_id: str, app_secret: str) -> None:
        self._app_id = app_id
        self._app_secret = app_secret
        self._token: TenantToken | None = None
        self._base_url = "https://open.feishu.cn/open-apis"

    async def send_text_to_chat(self, chat_id: str, text: str) -> None:
        await self.send_text(receive_id_type="chat_id", receive_id=chat_id, text=text)

    @retry(wait=wait_exponential(multiplier=1, min=1, max=8), stop=stop_after_attempt(3))
    async def send_text(self, receive_id_type: str, receive_id: str, text: str) -> None:
        token = await self._tenant_access_token()
        payload = {
            "receive_id": receive_id,
            "msg_type": "text",
            "content": json.dumps({"text": text}, ensure_ascii=False),
        }
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.post(
                f"{self._base_url}/im/v1/messages",
                params={"receive_id_type": receive_id_type},
                headers={"Authorization": f"Bearer {token}"},
                json=payload,
            )
            response.raise_for_status()
            data = response.json()
            if data.get("code") != 0:
                raise RuntimeError(f"Feishu send message failed: {data}")

    @retry(wait=wait_exponential(multiplier=1, min=1, max=8), stop=stop_after_attempt(3))
    async def _tenant_access_token(self) -> str:
        if self._token and self._token.expires_at > time.time() + 60:
            return self._token.value

        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.post(
                f"{self._base_url}/auth/v3/tenant_access_token/internal",
                json={"app_id": self._app_id, "app_secret": self._app_secret},
            )
            response.raise_for_status()
            data = response.json()

        if data.get("code") != 0:
            raise RuntimeError(f"Feishu token request failed: {data}")

        token = data["tenant_access_token"]
        expire = int(data.get("expire", 7200))
        self._token = TenantToken(value=token, expires_at=time.time() + expire)
        return token
