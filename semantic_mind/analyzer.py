"""
analyzer.py — 语义分析器（混合版）
三层分析：即时判断 → 记忆关联 → 策略决策。
classify_intent 优先 text2vec 嵌入匹配，detect_emotion 优先 cnsenti 词典，均带关键词 fallback。
"""

import re
from typing import Optional

try:
    from text2vec import SentenceModel
    # smoke test: try actually loading the model
    _T2V = True
except Exception:
    _T2V = False
try:
    from cnsenti import Emotion
    _CNS = True
except Exception:
    _CNS = False


class SemanticAnalyzer:
    """三层语义分析器。ML/词典优先，关键词兜底。"""

    INTENT_KW: dict[str, list[str]] = {
        "question":      ["?","？","什么","怎么","如何","为什么","哪个","谁","哪里","吗","呢","能否","可否"],
        "command":       ["帮我","请","查","搜索","生成","写","运行","打开","关闭","设置","保存"],
        "expression":    ["感觉","觉得","认为","好像","似乎","可能","也许","大概","有点","不太"],
        "exploration":   ["探索","尝试","实验","试试","看一下","研究","分析","思考","理解",
                          "想做","打算","打算做","计划","设计","构建","搭建"],
        "clarification": ["不是这个意思","不是","不对","不是这样","你再想想","重新","换一种"],
    }

    EMOTION_KW: dict[str, list[str]] = {
        "confused":   ["不知道","搞不清","混乱","困惑","迷茫","好像","似乎","不确定","缺点什么"],
        "curious":    ["好奇","想了解","探索","看看","试试","研究","怎么","为什么"],
        "frustrated": ["烦","糟糕","不行","失败","没用","太难","总是","又","还不行"],
        "excited":    ["太好了","有意思","很棒","不错","对","就是","这个好"],
        "concerned":  ["担心","怕","会不会","万一","风险","小心"],
        "determined": ["一定要","必须","绝对","下定决心","不管","无论"],
        "neutral":    [],
    }
    _INTENT_DESC: dict[str, str] = {
        "question": "提问、询问信息、想知道答案、求解疑惑",
        "command": "发出指令、要求执行操作、让助手做某事",
        "expression": "表达感受、分享想法、陈述观点、抒发情绪",
        "exploration": "探索思路、尝试方案、研究问题、思考可能性",
        "clarification": "纠正误解、要求重新理解、否认之前的说法",
    }
    _CNS_MAP = {"好":"excited","乐":"excited","哀":"concerned",
                "怒":"frustrated","惧":"concerned","恶":"frustrated","惊":"curious"}

    def __init__(self) -> None:
        self._model = self._cns_emo = self._intent_vecs = None  # type: ignore

    # ── 主入口 ──

    def __call__(self, text: str, memory_context: Optional[str] = None) -> dict:
        intent = self.classify_intent(text)
        emotion = self.detect_emotion(text)
        suf = self.assess_sufficiency(text)
        has_mem = bool(memory_context and memory_context.strip())
        return {
            "layer1": {"intent": intent, "emotion": emotion, "sufficiency": suf},
            "layer2": {"extracted_info": self.extract_valuable_info(text, intent),
                       "pending_actions": [], "has_relevant_memory": has_mem},
            "layer3": {"action": self.decide_action(intent, emotion, suf, has_mem),
                       "style": self.decide_style(intent, emotion)},
        }

    # ── 第一层：意图 + 情绪 ──

    def classify_intent(self, text: str) -> str:
        """意图分类：text2vec 语义匹配 → 关键词 fallback。"""
        r = self._intent_t2v(text)
        return r if r else self._intent_kw(text)

    def _intent_t2v(self, text: str) -> Optional[str]:
        """text2vec 余弦相似度匹配意图描述。"""
        if not _T2V: return None
        try:
            import numpy as np
            m = self._get_model()
            if m is None: return None
            emb = self._get_intent_embeddings(m)
            tv = m.encode([text])[0]
            best, best_sim = None, -1.0
            for name, iv in emb.items():
                sim = float(np.dot(tv, iv) / (np.linalg.norm(tv) * np.linalg.norm(iv) + 1e-8))
                if sim > best_sim:
                    best_sim, best = sim, name
            return best if best_sim >= 0.3 else None
        except Exception:
            return None

    def _intent_kw(self, text: str) -> str:
        """关键词匹配（fallback）。"""
        scores = {i: sum(1 for kw in kws if kw in text) for i, kws in self.INTENT_KW.items()}
        if not any(scores.values()): return "expression"
        return max(scores, key=scores.get)

    def detect_emotion(self, text: str) -> dict:
        """情绪检测：cnsenti 词典 → 关键词 fallback。"""
        r = self._emo_cns(text)
        return r if r else self._emo_kw(text)

    def _emo_cns(self, text: str) -> Optional[dict]:
        """cnsenti 词典情绪检测。"""
        if not _CNS: return None
        try:
            et = self._get_cnsenti()
            if et is None: return None
            cr = et.emotion_count(text)
            if not cr or all(v == 0 for v in cr.values()): return None
            best_cns = max(cr, key=cr.get)
            if sum(cr.values()) == 0: return None
            primary = self._CNS_MAP.get(best_cns, "neutral")
            intensity = min(9, 3 + cr[best_cns])
            sec = [self._CNS_MAP.get(k, "neutral") for k, v in cr.items() if v > 0 and k != best_cns][:2]
            return {"primary": primary, "intensity": intensity, "secondary": sec}
        except Exception:
            return None

    def _emo_kw(self, text: str) -> dict:
        """关键词匹配（fallback）。"""
        scores = {e: sum(1 for kw in kws if kw in text) for e, kws in self.EMOTION_KW.items()}
        if not any(scores.values()): return {"primary": "neutral", "intensity": 3, "secondary": []}
        primary = max(scores, key=scores.get)
        c = scores[primary]
        intensity = 7 if c >= 4 else (5 if c >= 2 else 3)
        sec = [e for e, sc in scores.items() if e != primary and sc > 0]
        return {"primary": primary, "intensity": intensity, "secondary": sec[:2]}

    def assess_sufficiency(self, text: str) -> str:
        """评估信息是否足以直接回答。"""
        vague = ["好像","似乎","可能","大概","也许","感觉","有点","大概"]
        if sum(1 for w in vague if w in text) >= 2: return "clarify"
        if "?" in text or "？" in text:
            return "probe" if len(text) < 15 else "direct_answer"
        if any(kw in text for kw in ["帮我","请","查","搜索","生成"]): return "direct_answer"
        if any(kw in text for kw in ["想","打算","探索","思考"]): return "probe"
        return "direct_answer"

    # ── 第二层：记忆关联 ──

    def extract_valuable_info(self, text: str, intent: str) -> list[dict]:
        """提取事实/偏好/目标等长期价值信息。"""
        result: list[dict] = []
        for pat in [r"我在(做|搞|开发|写|弄|处理)(.+?)(?:[，。！？\s]|$)",
                    r"我是(.+?)(?:[，。！？\s]|$)",
                    r"我(?:的|是)(.+?)(?:是|为)(.+?)(?:[，。！？\s]|$)"]:
            m = re.search(pat, text)
            if m and len(m.group(0).strip().rstrip("，。！？")) > 2:
                result.append({"type": "fact", "content": m.group(0).strip().rstrip("，。！？")})
        if m := re.search(r"我(?:喜欢|不喜欢|偏好|讨厌|更(?:喜欢|倾向))(.+?)(?:[，。！？\s]|$)", text):
            result.append({"type": "preference", "content": m.group(0).strip().rstrip("，。！？")})
        if m := re.search(r"我(?:要|想|打算|计划|决定|目标是)(.+?)(?:[，。！？\s]|$)", text):
            result.append({"type": "goal", "content": m.group(0).strip().rstrip("，。！？")})
        if intent == "expression" and len(text) > 10:
            result.append({"type": "pattern_candidate", "content": f"表达模式: {text[:40]}"})
        return result

    def identify_pending_relevance(self, text: str, pending_items: list[dict]) -> list[dict]:
        """判断用户是否确认/否定了 pending 推测。"""
        actions: list[dict] = []
        affirm = ["对","是的","没错","就是这样","确实","嗯","好","对的","是的"]
        deny = ["不是","不对","不是这样","错了","不是这个意思","你再想想"]
        for item in pending_items:
            if len(set(item.get("content", "")) & set(text)) >= 2:
                if any(a in text for a in affirm):
                    actions.append({"pending_id": item["id"], "action": "confirm"})
                elif any(d in text for d in deny):
                    actions.append({"pending_id": item["id"], "action": "deny"})
        return actions

    # ── 第三层：策略决策 ──

    def decide_action(self, intent: str, emotion: dict, sufficiency: str,
                      has_relevant_memory: bool) -> str:
        """综合意图、情绪、信息充足度决策行动。"""
        if emotion["primary"] == "confused" and emotion["intensity"] >= 5: return "clarify"
        if sufficiency == "clarify": return "clarify"
        if intent == "command": return "answer"
        if intent == "question": return "probe" if sufficiency == "probe" else "answer"
        if intent == "exploration": return "plan" if has_relevant_memory else "probe"
        if intent == "clarification": return "clarify"
        if intent == "expression" and emotion["primary"] in ("frustrated", "concerned"):
            return "probe"
        return "answer"

    def decide_style(self, intent: str, emotion: dict,
                     user_prefers_concise: bool = True) -> dict:
        """决定回复的详略、角度和语气。"""
        e = emotion["primary"]
        verbosity = "concise" if user_prefers_concise else "deep"
        angle = ("exploratory" if intent in ("exploration",)
                 or (intent == "question" and e == "curious")
                 else ("execution" if intent == "command" else "strategic"))
        tone = ("warm" if e in ("frustrated", "concerned")
                else ("analytical" if e in ("curious", "excited") else "neutral"))
        return {"verbosity": verbosity, "angle": angle, "tone": tone}

    # ── 懒加载 ──

    def _get_model(self):
        if self._model is None and _T2V:
            try: self._model = SentenceModel("shibing624/text2vec-base-chinese")
            except Exception: return None
        return self._model

    def _get_intent_embeddings(self, model) -> dict:
        if self._intent_vecs is None:
            names = list(self._INTENT_DESC.keys())
            self._intent_vecs = dict(zip(names, model.encode(list(self._INTENT_DESC.values()))))
        return self._intent_vecs

    def _get_cnsenti(self):
        if self._cns_emo is None and _CNS:
            try: self._cns_emo = Emotion()
            except Exception: return None
        return self._cns_emo


# 模块级便捷函数（兼容 main.py）
_analyzer = SemanticAnalyzer()

def analyze(text: str, memory_context: Optional[str] = None) -> dict:
    """便捷函数：调用 SemanticAnalyzer 的 __call__。"""
    return _analyzer(text, memory_context)
