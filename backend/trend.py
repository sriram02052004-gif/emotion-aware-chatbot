"""Emotional trend analysis over recent user turns."""
from collections import Counter
from database import get_emotion_history

NEGATIVE = {"sadness", "fear", "anger", "disgust"}


def analyze_trend(user_id, window=10):
    history = get_emotion_history(user_id, limit=window)
    if not history:
        return {"dominant_emotion": None, "trend_score": 0.0, "negative_ratio": 0.0, "samples": 0}
    emotions = [h["emotion"] for h in history]
    counts = Counter(emotions)
    dominant, n = counts.most_common(1)[0]
    total = len(emotions)
    negative = sum(1 for e in emotions if e in NEGATIVE)
    return {
        "dominant_emotion": dominant,
        "trend_score": round(n / total, 2),
        "negative_ratio": round(negative / total, 2),
        "samples": total,
    }
