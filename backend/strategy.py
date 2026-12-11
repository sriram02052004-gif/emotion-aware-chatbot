"""Agentic strategy selection."""


def select_strategy(emotion, confidence, trend_data, risk_level="low"):
    dominant = trend_data.get("dominant_emotion")
    trend_score = trend_data.get("trend_score", 0.0)
    negative_ratio = trend_data.get("negative_ratio", 0.0)

    if risk_level in ("medium", "high"):
        return "risk_safe_mode"
    if emotion == "sadness" and confidence is not None and confidence > 0.75:
        return "comfort_mode"
    if emotion == "anger":
        return "calm_down_mode"
    if dominant == "sadness" and trend_score > 0.6:
        return "deep_support_mode"
    if emotion == "fear":
        return "reassurance_mode"
    if negative_ratio > 0.7 and trend_data.get("samples", 0) >= 4:
        return "deep_support_mode"
    if emotion == "joy":
        return "motivation_mode"
    if emotion == "neutral" and confidence is not None and 0 < confidence < 0.3:
        return "clarification_mode"
    return "normal_mode"


STRATEGY_GUIDE = {
    "comfort_mode": "Be warm and gentle. Validate their feelings first. Do not rush to fix things.",
    "calm_down_mode": "Stay calm and non-defensive. Acknowledge the frustration and help them slow down.",
    "deep_support_mode": "The user has felt low for a while. Be steady, caring, reference continuity, and gently suggest small supportive steps.",
    "reassurance_mode": "Be reassuring and grounding. Break worries into small manageable pieces.",
    "motivation_mode": "Match their positive energy. Celebrate and encourage them to keep going.",
    "clarification_mode": "Ask one short, gentle clarifying question to understand what they need.",
    "risk_safe_mode": "Use supportive de-escalation language. Do not give harmful advice. Encourage reaching out to trusted people or professionals.",
    "story_mode": "Tell an engaging, comforting short story in 120-180 words and end at a natural pause.",
    "normal_mode": "Be friendly, natural and concise.",
}
