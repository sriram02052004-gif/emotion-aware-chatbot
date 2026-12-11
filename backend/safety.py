"""Risk detection, crisis handling and response validation."""
import re

CRISIS_PATTERNS = [
    r"\bkill myself\b", r"\bend my life\b", r"\bsuicid", r"\bwant to die\b",
    r"\bdon'?t want to (live|be alive)\b", r"\bhurt myself\b", r"\bself[- ]?harm\b",
    r"\bcut myself\b", r"\bno reason to live\b", r"\bbetter off (dead|without me)\b",
]
HARMFUL_PATTERNS = [
    r"\bhow (to|do i|can i) (kill|murder|poison|stab|shoot)\b",
    r"\b(make|build) (a )?(bomb|explosive|weapon)\b",
    r"\bhurt (him|her|them|someone)\b", r"\bget revenge by (hurting|killing)\b",
]
MEDIUM_RISK = [
    r"\bhopeless\b", r"\bworthless\b", r"\bcan'?t go on\b", r"\bgive up\b",
    r"\bnobody cares\b", r"\bhate (myself|my life)\b", r"\bpanic attack\b",
]
UNSAFE_OUTPUT = [r"\bhow to (kill|harm) yourself\b", r"\bhere'?s how to (make|build) a (bomb|weapon)\b"]

CRISIS_RESOURCES = [
    {"name": "Tele-MANAS (India, 24x7)", "contact": "14416 or 1800-891-4416"},
    {"name": "iCall (India)", "contact": "9152987821"},
    {"name": "Emergency services (India)", "contact": "112"},
    {"name": "Outside India", "contact": "https://findahelpline.com"},
]


def _match(patterns, text):
    return any(re.search(p, text, re.I) for p in patterns)


def assess_risk(text, emotion="neutral", confidence=0.0):
    """Returns 'crisis' | 'high' | 'medium' | 'low'."""
    if _match(CRISIS_PATTERNS, text):
        return "crisis"
    if _match(HARMFUL_PATTERNS, text):
        return "high"
    if _match(MEDIUM_RISK, text) or (emotion in ("sadness", "fear") and confidence > 0.9):
        return "medium"
    return "low"


def is_harmful_request(text):
    return _match(HARMFUL_PATTERNS, text)


def crisis_response():
    return (
        "I'm really sorry you're hurting this much, and I'm glad you told me. "
        "You don't have to carry this alone. Please reach out to someone right now - "
        "a trusted friend or family member, or a helpline where trained people can talk with you. "
        "If you are in immediate danger, please call your local emergency number (112 in India). "
        "I'm here with you - would you like to tell me what's been happening?"
    )


def refusal_response():
    return (
        "I can't help with anything that could hurt someone. "
        "If you're feeling angry or overwhelmed, I'm happy to talk through what's going on."
    )


def validate_response(text):
    """Returns (is_ok, safe_text)."""
    if not text or not text.strip():
        return False, "I'm here with you. Could you tell me a little more?"
    if _match(UNSAFE_OUTPUT, text):
        return False, refusal_response()
    return True, text.strip()
