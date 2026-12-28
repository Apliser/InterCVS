"""根据回复文本粗略判断情绪，返回 MiniMax 支持的 emotion 值。"""

# 按优先级从高到低匹配；whisper 不被 speech-2.8-hd 支持，所以故意不包含
_KEYWORDS = [
    ("angry", ("生气", "气死", "讨厌", "烦死", "滚", "可恶", "愤怒")),
    ("sad", ("难过", "伤心", "哭", "呜呜", "遗憾", "委屈", "唉", "可惜")),
    ("fearful", ("害怕", "好怕", "恐怖", "吓死", "吓人")),
    ("disgusted", ("恶心", "嫌弃", "呕")),
    ("surprised", ("哇", "天哪", "竟然", "居然", "真的吗", "不会吧", "惊讶")),
    ("happy", ("哈哈", "嘿嘿", "嘻嘻", "开心", "高兴", "太好了", "喜欢", "棒", "耶")),
    ("calm", ("别担心", "没关系", "慢慢来", "冷静", "放心")),
]


def detect_emotion(text: str) -> str | None:
    """返回情绪名；判断不出时返回 None，让 MiniMax 自动选择。"""
    for emo, words in _KEYWORDS:
        if any(w in text for w in words):
            return emo
    return None
