"""Deduplication, throttling, flood guard and cost tracking."""
import time
from collections import defaultdict, deque
from difflib import SequenceMatcher


class MessageDeduplicator:
    def __init__(self, time_window_ms: int = 2000, similarity_threshold: float = 0.85):
        self.time_window_ms = time_window_ms
        self.similarity_threshold = similarity_threshold
        self.message_history = {}

    @staticmethod
    def _normalize_text(text: str) -> str:
        return " ".join(text.lower().strip().split())

    def _text_similarity(self, a: str, b: str) -> float:
        n1, n2 = self._normalize_text(a), self._normalize_text(b)
        if n1 == n2:
            return 1.0
        return SequenceMatcher(None, n1, n2).ratio()

    def is_duplicate(self, session_id: str, text: str):
        now = time.time() * 1000
        history = self.message_history.setdefault(session_id, [])
        history[:] = [h for h in history if now - h[1] <= self.time_window_ms]
        for prev_text, prev_ts in history:
            sim = self._text_similarity(text, prev_text)
            diff = now - prev_ts
            if sim >= self.similarity_threshold and diff < 1000:
                return True, f"Duplicate detected (similarity: {sim:.0%}, within {diff:.0f}ms)"
        history.append((text, now))
        return False, None

    def reset(self, session_id):
        self.message_history.pop(session_id, None)


class ThrottleManager:
    """Minimum gap between final voice transcripts of a session."""
    def __init__(self, min_interval_s: float = 1.5):
        self.min_interval_s = min_interval_s
        self.last = {}

    def check(self, session_id):
        now = time.time()
        prev = self.last.get(session_id)
        if prev is not None and now - prev < self.min_interval_s:
            return False, round(self.min_interval_s - (now - prev), 1)
        self.last[session_id] = now
        return True, 0.0

    def reset(self, session_id):
        self.last.pop(session_id, None)


class FloodGuard:
    """Sliding-window rate limiter."""
    def __init__(self, max_requests: int = 8, window_s: float = 10.0):
        self.max_requests = max_requests
        self.window_s = window_s
        self.hits = defaultdict(deque)

    def allow(self, session_id):
        now = time.time()
        q = self.hits[session_id]
        while q and now - q[0] > self.window_s:
            q.popleft()
        if len(q) >= self.max_requests:
            return False
        q.append(now)
        return True

    def reset(self, session_id):
        self.hits.pop(session_id, None)


class CostTracker:
    # Groq llama-3.3-70b-versatile pricing (USD per 1M tokens) - update if pricing changes
    INPUT_PER_M = 0.59
    OUTPUT_PER_M = 0.79

    def __init__(self, budget_usd: float = 0.50):
        self.budget = budget_usd
        self.sessions = defaultdict(lambda: {"input_tokens": 0, "output_tokens": 0, "cost": 0.0, "calls": 0})

    def add(self, session_id, usage):
        s = self.sessions[session_id]
        s["input_tokens"] += usage.get("input_tokens", 0)
        s["output_tokens"] += usage.get("output_tokens", 0)
        s["calls"] += 1
        s["cost"] = (s["input_tokens"] * self.INPUT_PER_M + s["output_tokens"] * self.OUTPUT_PER_M) / 1_000_000
        return self.summary(session_id)

    def summary(self, session_id):
        s = self.sessions[session_id]
        return {
            "current_cost": round(s["cost"], 6),
            "budget": self.budget,
            "usage_percent": round(100 * s["cost"] / self.budget, 2) if self.budget else 0.0,
            "input_tokens": s["input_tokens"],
            "output_tokens": s["output_tokens"],
            "calls": s["calls"],
        }

    def over_budget(self, session_id):
        return self.sessions[session_id]["cost"] >= self.budget

    def reset(self, session_id):
        self.sessions.pop(session_id, None)
