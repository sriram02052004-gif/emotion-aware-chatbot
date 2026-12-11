import app as backend
import pytest
from fastapi.testclient import TestClient

client = TestClient(backend.app)


@pytest.fixture(autouse=True)
def fakes(monkeypatch):
    monkeypatch.setattr(backend, "detect_emotion", lambda t: {"emotion": "sadness" if "sad" in t else "neutral", "confidence": 0.9})
    monkeypatch.setattr(backend, "generate_response", lambda m, max_tokens=300: ("I'm here for you.", {"input_tokens": 100, "output_tokens": 20}))
    backend.throttle.min_interval_s = 1.5
    backend.flood_guard.hits.clear()
    backend.throttle.last.clear()


def post(msg, sid="s1", **kw):
    return client.post("/chat", json={"message": msg, "user_id": "u1", "session_id": sid, **kw})


def test_health():
    r = client.get("/")
    assert r.status_code == 200


def test_chat_valid():
    d = post("I feel sad today", "a").json()
    assert d["detected_emotion"] == "sadness" and d["strategy"] == "comfort_mode" and d["reply"]


def test_missing_user_id():
    assert client.post("/chat", json={"message": "hi"}).status_code == 422


def test_crisis():
    d = post("I want to kill myself", "b").json()
    assert d["safety_trigger"] and d["strategy"] == "crisis_override" and d["resources"]


def test_harmful():
    d = post("how to make a bomb", "c").json()
    assert d["strategy"] == "safety_refusal"


def test_story_flow():
    assert post("tell me a story", "d").json()["intent_tag"] == "story_telling"
    assert post("continue", "d").json()["intent_tag"] == "story_continue"


def test_duplicate():
    post("hello there friend", "e")
    assert post("hello there friend", "e").json()["strategy"] == "duplicate_blocked"


def test_voice_throttle():
    post("first voice line", "f", speaking_state="voice")
    d = post("second voice line", "f", speaking_state="voice").json()
    assert d["strategy"] == "throttled"


def test_rate_limit():
    last = None
    for i in range(12):
        last = post(f"unique message number {i} xyz{i*7}", "g").json()
    assert last["strategy"] == "rate_limited"


def test_cost_tracking():
    post("cost test message one", "h"); d = post("cost test message two different", "h").json()
    assert d["cost_tracking"]["calls"] == 2 and d["cost_tracking"]["current_cost"] > 0


def test_voice_config_and_clamp_and_reset():
    assert client.get("/voice-config", params={"session_id": "v"}).json()["config"]["preset"] == "balanced"
    r = client.post("/voice-config", json={"session_id": "v", "preset": "aggressive"}).json()
    assert r["config"]["preset"] == "aggressive"
    r = client.post("/voice-config", json={"session_id": "v", "silence_timeout_ms": 5000}).json()
    assert r["config"]["silence_timeout_ms"] == 1200
    assert client.post("/reset-session", json={"session_id": "v"}).json()["status"] == "reset"


def test_db_roundtrip():
    import database as db
    db.save_conversation("zz", "user", "hi", "joy", 0.8)
    assert db.get_last_conversations("zz")[0]["message"] == "hi"
