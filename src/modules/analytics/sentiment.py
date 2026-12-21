POSITIVE = ["хорош", "успех", "рост", "развит", "улучш", "позитив", "надежн", "качеств", "поддержк", "достижен"]
NEGATIVE = ["плох", "убыт", "демонтаж", "отключ", "бойкот", "кризис", "скандал", "нарушен", "сокращен", "увольн", "проблем", "негатив", "авар", "угроза"]


def score_text(text: str) -> float:
    if not text:
        return 0.0
    t = text.lower()
    pos = sum(1 for w in POSITIVE if w in t)
    neg = sum(1 for w in NEGATIVE if w in t)
    total = pos + neg
    if total == 0:
        return 0.0
    return round((pos - neg) / total, 3)
