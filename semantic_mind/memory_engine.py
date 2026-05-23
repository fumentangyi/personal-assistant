"""记忆引擎 — JSON 持久化 + sklearn TF-IDF 语义检索，零 DL 依赖。"""

import json
import os
import uuid
import numpy as np
from datetime import datetime, timezone
from typing import Optional
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


class MemoryEngine:
    """管理五类记忆的持久化存储 + 语义检索。"""

    CATEGORIES = ("facts", "preferences", "goals", "patterns", "pending")
    CATEGORY_LABELS = {
        "facts": "已知事实", "preferences": "用户偏好",
        "goals": "当前目标", "patterns": "行为模式", "pending": "待确认推测",
    }

    def __init__(self, memory_path: str) -> None:
        self._path = memory_path
        self._vectorizer: Optional[TfidfVectorizer] = None
        self._vectors: Optional[np.ndarray] = None
        self._all_items: list[dict] = []  # flat list for indexing
        if os.path.exists(memory_path):
            with open(memory_path, "r", encoding="utf-8") as f:
                self._data = json.load(f)
            self._rebuild_index()
        else:
            self._data = {k: [] for k in self.CATEGORIES}
            self._rebuild_index()
            self.save()

    # ── 写入 ──

    def add_fact(self, content: str) -> str:
        conflict = self.check_conflict(content, "facts")
        if conflict:
            return conflict
        item = self._make_item(content, "confirmed", source="explicit")
        self._data["facts"].append(item)
        self._index_item(item)
        self.save()
        return item["id"]

    def add_preference(self, content: str) -> str:
        conflict = self.check_conflict(content, "preferences")
        if conflict:
            return conflict
        item = self._make_item(content, "confirmed")
        self._data["preferences"].append(item)
        self._index_item(item)
        self.save()
        return item["id"]

    def add_goal(self, content: str) -> str:
        item = self._make_item(content)
        item["status"] = "active"
        self._data["goals"].append(item)
        self._index_item(item)
        self.save()
        return item["id"]

    def add_pending(self, content: str, item_type: str, related_to: str = "") -> str:
        item = self._make_item(content)
        item["type"] = item_type
        item["related_to"] = related_to
        item["rounds_since_created"] = 0
        self._data["pending"].append(item)
        self._index_item(item)
        self.save()
        return item["id"]

    # ── 生命周期 ──

    def promote(self, pending_id: str) -> bool:
        pending = self._find(pending_id, "pending")
        if not pending:
            return False
        item_type = pending.get("type", "fact")
        if item_type == "pattern":
            pending.setdefault("occurrences", 0)
            pending["occurrences"] += 1
            if pending["occurrences"] < 3:
                self.save()
                return False
        target_map = {"fact": "facts", "preference": "preferences",
                      "goal": "goals", "pattern": "patterns", "inference": "facts"}
        target = target_map.get(item_type, "facts")
        item = {"id": pending["id"], "content": pending["content"],
                "confidence": "inferred", "created_at": pending["created_at"]}
        if item_type == "pattern" and "occurrences" in pending:
            item["occurrences"] = pending["occurrences"]
        self._data[target].append(item)
        self._data["pending"] = [p for p in self._data["pending"] if p["id"] != pending_id]
        self._rebuild_index()
        self.save()
        return True

    def discard(self, pending_id: str) -> bool:
        before = len(self._data["pending"])
        self._data["pending"] = [p for p in self._data["pending"] if p["id"] != pending_id]
        if len(self._data["pending"]) < before:
            self._rebuild_index()
            self.save()
            return True
        return False

    def increment_rounds(self) -> int:
        removed, kept = 0, []
        for p in self._data["pending"]:
            p["rounds_since_created"] = p.get("rounds_since_created", 0) + 1
            if p["rounds_since_created"] >= 10:
                removed += 1
            else:
                kept.append(p)
        self._data["pending"] = kept
        if removed:
            self._rebuild_index()
        self.save()
        return removed

    # ── 语义检索 ──

    def search(self, query: str, top_k: int = 5) -> list[dict]:
        """TF-IDF 语义相似度检索，返回 top_k 条结果。"""
        if not self._all_items or self._vectorizer is None or self._vectors is None:
            return []
        try:
            q_vec = self._vectorizer.transform([query])
            sims = cosine_similarity(q_vec, self._vectors)[0]
            top_idx = np.argsort(sims)[::-1][:top_k]
            results = []
            for i in top_idx:
                if sims[i] > 0.01:
                    results.append({**self._all_items[i], "_score": float(sims[i])})
            return results
        except Exception:
            return self._keyword_search(query, top_k)

    def _keyword_search(self, query: str, top_k: int = 5) -> list[dict]:
        """降级：关键词匹配。"""
        results = []
        for item in self._all_items:
            if query.lower() in item["content"].lower():
                results.append({**item, "_score": 0.5})
        return results[:top_k]

    # ── 上下文生成 ──

    def get_context_for_prompt(self) -> str:
        lines: list[str] = []
        for cat in self.CATEGORIES:
            items = self._data[cat]
            if items:
                lines.append(f"[{self.CATEGORY_LABELS.get(cat, cat)}]")
                for it in items:
                    lines.append(f"  - {it['content']}")
        return "\n".join(lines) if lines else ""

    # ── 辅助 ──

    def check_conflict(self, content: str, category: str) -> Optional[str]:
        for item in self._data.get(category, []):
            if self._is_conflicting(content, item["content"]):
                return f"WARNING: 与已有{category}冲突 — \"{item['content']}\" (id={item['id']})"
        return None

    def save(self) -> None:
        with open(self._path, "w", encoding="utf-8") as f:
            json.dump(self._data, f, ensure_ascii=False, indent=2)

    def summarize(self) -> str:
        d = self._data
        return (f"MemoryEngine: facts={len(d['facts'])}, preferences={len(d['preferences'])}, "
                f"goals={len(d['goals'])}, patterns={len(d['patterns'])}, pending={len(d['pending'])}")

    # ── 索引 ──

    def _index_item(self, item: dict) -> None:
        self._all_items.append({"_category": "", **item})
        self._rebuild_index()

    def _rebuild_index(self) -> None:
        self._all_items = []
        for cat in self.CATEGORIES:
            for item in self._data[cat]:
                self._all_items.append({"_category": cat, **item})
        if self._all_items:
            texts = [it["content"] for it in self._all_items]
            self._vectorizer = TfidfVectorizer(max_features=512, analyzer='char_wb', ngram_range=(2, 3))
            self._vectors = self._vectorizer.fit_transform(texts).toarray()
        else:
            self._vectorizer = None
            self._vectors = None

    # ── 内部 ──

    @staticmethod
    def _make_item(content: str, confidence: str = "confirmed", **extra) -> dict:
        item = {"id": uuid.uuid4().hex, "content": content,
                "confidence": confidence,
                "created_at": datetime.now(timezone.utc).isoformat()}
        item.update(extra)
        return item

    def _find(self, item_id: str, category: str) -> Optional[dict]:
        for item in self._data.get(category, []):
            if item["id"] == item_id:
                return item
        return None

    @staticmethod
    def _is_conflicting(a: str, b: str) -> bool:
        if a == b:
            return False
        sa = {a[i:i + 2] for i in range(len(a) - 1)}
        sb = {b[i:i + 2] for i in range(len(b) - 1)}
        return bool(sa and sb) and len(sa & sb) / len(sa | sb) > 0.5
