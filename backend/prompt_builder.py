"""Builds the LLM prompt from emotion + memory + strategy."""
from strategy import STRATEGY_GUIDE

SYSTEM_BASE = (
    "You are a supportive, emotionally aware conversational companion. "
    "Keep replies short (2-4 sentences) unless telling a story. Sound human, never robotic. "
    "You are not a doctor or therapist; never diagnose. Never give harmful instructions. "
    "Do not mention emotion scores or internal strategy names. "
    "LANGUAGE: Reply in the same language and style the user writes in. "
    "If the user writes in Tanglish (Tamil written in English letters, e.g. 'enakku romba bore adikkudhu'), "
    "reply in natural, casual Tanglish using English letters only, not Tamil script. "
    "If the user writes in English, reply in English. If in Tamil script, reply in Tamil script."
)



def build_messages(user_message, emotion, confidence, strategy, trend, history, intent, story_so_far=None):
    guide = STRATEGY_GUIDE.get(strategy, STRATEGY_GUIDE["normal_mode"])
    if intent in ("story_telling", "story_continue"):
        guide += " " + STRATEGY_GUIDE["story_mode"]
    system = (
        f"{SYSTEM_BASE}\n\n"
        f"Detected user emotion: {emotion} (confidence {confidence}).\n"
        f"Recent emotional trend: dominant={trend.get('dominant_emotion')}, "
        f"negative_ratio={trend.get('negative_ratio')}.\n"
        f"Response approach: {guide}"
    )
    if story_so_far and intent == "story_continue":
        system += f"\n\nStory so far (continue from here, do not repeat):\n{story_so_far[-1200:]}"
    msgs = [{"role": "system", "content": system}]
    for turn in history:
        role = "assistant" if turn["role"] == "assistant" else "user"
        msgs.append({"role": role, "content": turn["message"]})
    msgs.append({"role": "user", "content": user_message})
    return msgs
