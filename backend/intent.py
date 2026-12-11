"""Lightweight rule-based intent detection."""
import re

STORY_START = re.compile(r"\b(tell|narrate|say)\b.*\bstory\b|\bstory\b.*\b(please|time)\b", re.I)
CONTINUE = re.compile(r"^\s*(continue|go on|and then\??|next|keep going)\s*[.!]?\s*$", re.I)
GREETING = re.compile(r"^\s*(hi|hello|hey|good (morning|evening|afternoon))\b", re.I)
ADVICE = re.compile(r"\b(what should i|how do i|any (tips|advice)|help me)\b", re.I)


def detect_intent(text, story_active=False):
    if story_active and CONTINUE.match(text):
        return "story_continue"
    if STORY_START.search(text):
        return "story_telling"
    if GREETING.match(text):
        return "greeting"
    if ADVICE.search(text):
        return "advice_seeking"
    if text.strip().endswith("?"):
        return "question"
    return "general"
