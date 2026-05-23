from __future__ import annotations

from pathlib import Path


class FeishuState:
    def __init__(self, path: str | Path = "data/feishu_last_chat_id.txt") -> None:
        self._path = Path(path)

    def save_last_chat_id(self, chat_id: str) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.write_text(chat_id, encoding="utf-8")

    def load_last_chat_id(self) -> str | None:
        if not self._path.exists():
            return None
        value = self._path.read_text(encoding="utf-8").strip()
        return value or None
