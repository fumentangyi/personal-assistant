"""
feedback.py — 用户反馈检测器
从用户对助手回复的回应中判断赞同/反对/中立态度。
三层规则组合：强信号词 → 句式模式 → 弱信号综合。
"""

from typing import Optional


def detect_feedback(user_reply: str) -> dict:
    """
    检测用户对助手上一轮回复的反馈态度。
    返回 {"verdict": "approve"|"disapprove"|"neutral", "confidence": float, "signal": str}
    """
    text = user_reply.strip()

    # 第一层：强信号词（置信度 >= 0.8 直接返回）
    verdict, confidence, signal = _layer1_strong_signals(text)
    if verdict and confidence >= 0.8:
        return {"verdict": verdict, "confidence": confidence, "signal": signal}

    # 第二层：句式结构模式（置信度 >= 0.6 直接返回）
    verdict, confidence, signal = _layer2_patterns(text)
    if verdict and confidence >= 0.6:
        return {"verdict": verdict, "confidence": confidence, "signal": signal}

    # 第三层：弱信号综合推断
    return _layer3_weak_signals(text)


def _layer1_strong_signals(text: str) -> tuple[Optional[str], float, str]:
    """明确表态词/短语，置信度高。但需排雷：赞同词+转折=非赞同。"""

    # 先检查反对强信号（优先级高于赞同，因为"是的，但是不对"应判为反对）
    _disapprove_kw = [
        "不是这个意思", "你搞错了", "完全不对", "不是这样", "你说错了",
        "没帮上忙", "完全没用", "不对不对", "帮不上忙", "误解了",
        "不对", "不是", "错了", "没用", "不行",
    ]
    for kw in sorted(_disapprove_kw, key=len, reverse=True):  # 长词优先
        if kw in text:
            return ("disapprove", 0.9, f"明确反对词: '{kw}'")

    # "但是"/"但" 后紧跟否定 → 整体为反对
    if _has_but_negation(text):
        return ("disapprove", 0.85, "赞同后转折否定")

    # 赞同信号（简短确认优先于长文本）
    _approve_short = ["对的", "对", "是的", "没错", "就是", "好"]
    if len(text) <= 4:
        for kw in _approve_short:
            if text == kw or (len(text) <= 4 and kw in text):
                return ("approve", 0.9, f"简短确认: '{text}'")

    _approve_kw = [
        "你说得对", "完全正确", "正是如此", "正解", "理解了", "明白了",
        "没错", "就是", "是的", "确实", "太好了", "很棒", "很对", "正确",
        "懂了", "清楚了", "好主意", "对对对", "对对",
    ]
    for kw in sorted(_approve_kw, key=len, reverse=True):
        if kw in text:
            return ("approve", 0.9, f"明确赞同词: '{kw}'")

    return (None, 0.0, "")


def _has_but_negation(text: str) -> bool:
    """检测 "是的，但是X不对" 等转折否定模式。"""
    but_patterns = ["但是", "但"]
    neg_patterns = [*_layer1_neg_words()]
    for bp in but_patterns:
        if bp in text:
            after_but = text[text.index(bp) + len(bp):]
            for np in neg_patterns:
                if np in after_but:
                    return True
    return False


def _layer1_neg_words() -> list[str]:
    return ["不对", "不是", "错了", "不对的", "不正确", "不行", "没用"]


def _layer2_patterns(text: str) -> tuple[Optional[str], float, str]:
    """词组搭配和句式结构判断。"""

    approve_rules = [
        (["谢谢", "感谢", "多谢"], "approve", 0.7, "感谢回应"),
        (["有道理", "有启发", "思路不错", "这个角度"], "approve", 0.7, "认可句式"),
        (["试了", "用了你的", "按照你说"], "approve", 0.65, "采纳行动"),
        (["嗯，", "好，", "好的，"], "approve", 0.55, "肯定回应词"),
    ]

    disapprove_rules = [
        (["你没理解", "你没明白", "你误解", "你没懂"], "disapprove", 0.75, "指责误解"),
        (["我要的不是", "不是我要的", "我指的不是"], "disapprove", 0.75, "纠正意图"),
        (["太复杂了", "太麻烦了", "不实用", "用不了"], "disapprove", 0.65, "负面评价"),
    ]

    neutral_rules = [
        (["对，但是", "对，但", "是的，但是", "是好，但"], "disapprove", 0.65, "赞同后转折→视为否定"),
        (["再试", "再查", "再想", "再给", "再来"], "neutral", 0.55, "要求重试"),
    ]

    all_rules = approve_rules + disapprove_rules + neutral_rules
    for patterns, verdict, conf, signal_base in all_rules:
        for pat in patterns:
            if pat in text:
                return (verdict, conf, f"{signal_base}: '{pat}'")

    return (None, 0.0, "")


def _layer3_weak_signals(text: str) -> dict:
    """弱信号词计数 + 追问检测，综合推断态度。"""
    pos_words = ["好", "可以", "行", "不错", "嗯", "喔", "好的", "挺好", "还行", "对的"]
    neg_words = ["额", "唉", "算了", "还是", "再想想", "换", "重新", "不是"]
    question_indicators = ["?", "？", "什么", "怎么", "如何", "哪里", "哪个"]

    pos_count = sum(1 for w in pos_words if w in text)
    neg_count = sum(1 for w in neg_words if w in text)
    has_question = any(q in text for q in question_indicators)

    if pos_count > neg_count and not has_question:
        return {"verdict": "approve", "confidence": 0.45, "signal": "正向弱信号占比高"}
    elif neg_count > pos_count:
        return {"verdict": "disapprove", "confidence": 0.45, "signal": "负向弱信号占比高"}
    elif has_question:
        return {"verdict": "neutral", "confidence": 0.5, "signal": "追问而非表态"}
    else:
        return {"verdict": "neutral", "confidence": 0.3, "signal": "无明确信号"}
