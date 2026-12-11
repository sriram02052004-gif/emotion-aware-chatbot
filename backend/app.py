"""FastAPI backend for the Emotion-Aware Agentic AI Chatbot."""
import os
import uuid
from typing import Optional

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

load_dotenv()

import database as db
from emotion import detect_emotion
from intent import detect_intent
from llm import generate_response
from optimization import CostTracker, FloodGuard, MessageDeduplicator, ThrottleManager
from prompt_builder import build_messages
from safety import (CRISIS_RESOURCES, assess_risk, crisis_response,
                    is_harmful_request, refusal_response, validate_response)
from strategy import select_strategy
from trend import analyze_trend
from voice_config import VOICE_PRESETS, VoiceOptimizationConfig

app = FastAPI(title="Emotion-Aware Agentic AI Chatbot")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[os.getenv("FRONTEND_ORIGIN", "http://localhost:5173"), "http://127.0.0.1:5173"],
    allow_methods=["*"], allow_headers=["*"],
)

db.init_db()

deduplicator = MessageDeduplicator()
throttle = ThrottleManager()
flood_guard = FloodGuard()
cost_tracker = CostTracker(float(os.getenv("SESSION_BUDGET_USD", "0.50")))
voice_configs = {}
story_state = {}


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    user_id: str = Field(..., min_length=1)
    session_id: Optional[str] = None
    turn_id: Optional[str] = None
    final_transcript: bool = True
    speaking_state: Optional[str] = "text"


class VoiceConfigRequest(BaseModel):
    session_id: str
    preset: Optional[str] = None
    silence_timeout_ms: Optional[int] = None


class ResetRequest(BaseModel):
    session_id: str
    user_id: Optional[str] = None
    clear_history: bool = False


def _get_voice(session_id) -> VoiceOptimizationConfig:
    if session_id not in voice_configs:
        voice_configs[session_id] = VoiceOptimizationConfig()
    return voice_configs[session_id]


def _result(req, session_id, turn_id, reply, emotion="neutral", confidence=0.0,
            strategy="normal_mode", intent="general", risk="low", safety=False,
            path=None, resources=None):
    return {
        "user_id": req.user_id, "session_id": session_id, "turn_id": turn_id,
        "reply": reply, "detected_emotion": emotion, "confidence": confidence,
        "strategy": strategy, "intent_tag": intent, "risk_level": risk,
        "safety_trigger": safety, "resources": resources or [],
        "reasoning_path": path or [],
        "cost_tracking": cost_tracker.summary(session_id),
    }


@app.get("/")
def home():
    return {"message": "Emotion Chatbot Backend Running"}


@app.post("/chat")
def chat(request: ChatRequest):
    user_message = request.message.strip()
    user_id = request.user_id
    session_id = (request.session_id or f"text-{user_id}").strip()
    turn_id = (request.turn_id or str(uuid.uuid4())).strip()

    # ---- request protection -------------------------------------------------
    if not flood_guard.allow(session_id):
        return _result(request, session_id, turn_id,
                       "You're sending messages very quickly. Please wait a few seconds.",
                       strategy="rate_limited", path=["flood_guard"])

    if request.speaking_state == "voice" and request.final_transcript:
        ok, wait = throttle.check(session_id)
        if not ok:
            return _result(request, session_id, turn_id,
                           f"Give me a moment - please wait {wait}s before speaking again.",
                           strategy="throttled", path=["throttle"])

    is_dup, _ = deduplicator.is_duplicate(session_id, user_message)
    if is_dup:
        return _result(request, session_id, turn_id,
                       "I already got that message. Feel free to add more detail or ask something new.",
                       strategy="duplicate_blocked", path=["deduplication"])

    # ---- perception ---------------------------------------------------------
    emo = detect_emotion(user_message)
    emotion, confidence = emo["emotion"], emo["confidence"]
    risk = assess_risk(user_message, emotion, confidence)
    story = story_state.get(session_id)
    intent = detect_intent(user_message, story_active=bool(story))
    path = [f"emotion:{emotion}({confidence})", f"intent:{intent}", f"risk:{risk}"]

    history = db.get_last_conversations(user_id, limit=6)  # before saving this turn
    db.save_conversation(user_id, "user", user_message, emotion, confidence, session_id)

    # ---- safety gates -------------------------------------------------------
    if risk == "crisis":
        reply = crisis_response()
        db.save_conversation(user_id, "assistant", reply, None, None, session_id, "crisis_override")
        return _result(request, session_id, turn_id, reply, emotion, confidence,
                       "crisis_override", intent, risk, True, path + ["crisis_override"], CRISIS_RESOURCES)

    if is_harmful_request(user_message):
        reply = refusal_response()
        db.save_conversation(user_id, "assistant", reply, None, None, session_id, "refusal")
        return _result(request, session_id, turn_id, reply, emotion, confidence,
                       "safety_refusal", intent, risk, True, path + ["harmful_request_refused"])

    # ---- reasoning ----------------------------------------------------------
    trend = analyze_trend(user_id)
    strategy = select_strategy(emotion, confidence, trend, risk)
    if intent in ("story_telling", "story_continue"):
        strategy = "story_mode"
    path += [f"trend:{trend.get('dominant_emotion')}", f"strategy:{strategy}"]

    if cost_tracker.over_budget(session_id):
        reply = "We've reached this session's usage limit. Please start a new session to continue."
        return _result(request, session_id, turn_id, reply, emotion, confidence,
                       "budget_exceeded", intent, risk, False, path + ["budget_exceeded"])

    # ---- generation ---------------------------------------------------------
    story_text = story["text"] if story else None
    messages = build_messages(user_message, emotion, confidence, strategy, trend,
                              history, intent, story_text)
    max_tokens = 450 if strategy == "story_mode" else 300
    raw, usage = generate_response(messages, max_tokens=max_tokens)
    ok, reply = validate_response(raw)
    if not ok:
        path.append("response_filtered")
    cost_tracker.add(session_id, usage)

    if intent == "story_telling":
        story_state[session_id] = {"text": reply}
    elif intent == "story_continue" and story:
        story["text"] += "\n" + reply
    elif story and intent not in ("story_continue",):
        story_state.pop(session_id, None)  # user moved on

    db.save_conversation(user_id, "assistant", reply, None, None, session_id, strategy)
    return _result(request, session_id, turn_id, reply, emotion, confidence,
                   strategy, intent, risk, False, path + ["llm_generated"])


@app.get("/voice-config")
def get_voice_config(session_id: str):
    cfg = _get_voice(session_id)
    return {"session_id": session_id, "config": cfg.get_config(), "presets": list(VOICE_PRESETS.keys())}


@app.post("/voice-config")
def set_voice_config(req: VoiceConfigRequest):
    if req.preset and req.preset in VOICE_PRESETS:
        voice_configs[req.session_id] = VoiceOptimizationConfig(req.preset)
    cfg = _get_voice(req.session_id)
    if req.silence_timeout_ms is not None:
        cfg.set_silence_timeout(req.silence_timeout_ms)
    return {"session_id": req.session_id, "config": cfg.get_config(), "presets": list(VOICE_PRESETS.keys())}


@app.post("/reset-session")
def reset_session(req: ResetRequest):
    sid = req.session_id
    cost_tracker.reset(sid)
    deduplicator.reset(sid)
    throttle.reset(sid)
    flood_guard.reset(sid)
    voice_configs.pop(sid, None)
    story_state.pop(sid, None)
    if req.clear_history and req.user_id:
        db.clear_user(req.user_id)
    return {"status": "reset", "session_id": sid}


@app.get("/emotion-history/{user_id}")
def emotion_history(user_id: str, limit: int = 20):
    return {"user_id": user_id, "history": db.get_emotion_history(user_id, limit),
            "trend": analyze_trend(user_id)}


@app.get("/cost/{session_id}")
def cost(session_id: str):
    return cost_tracker.summary(session_id)
