"""Groq LLM wrapper (llama-3.3-70b-versatile)."""
import os
from dotenv import load_dotenv

load_dotenv()
MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
_client = None

FALLBACK = "I'm here and listening. Could you tell me a bit more about how you're feeling?"


def _get_client():
    global _client
    if _client is None:
        key = os.getenv("GROQ_API_KEY")
        if not key:
            return None
        from groq import Groq
        _client = Groq(api_key=key)
    return _client


def generate_response(messages, max_tokens=300, temperature=0.7):
    """Returns (text, usage) where usage = {"input_tokens", "output_tokens"}."""
    client = _get_client()
    if client is None:
        return FALLBACK + " (LLM not configured: set GROQ_API_KEY)", {"input_tokens": 0, "output_tokens": 0}
    try:
        res = client.chat.completions.create(
            model=MODEL, messages=messages, max_tokens=max_tokens, temperature=temperature
        )
        usage = {
            "input_tokens": getattr(res.usage, "prompt_tokens", 0),
            "output_tokens": getattr(res.usage, "completion_tokens", 0),
        }
        return res.choices[0].message.content, usage
    except Exception as exc:
        print("LLM error:", exc)
        return FALLBACK, {"input_tokens": 0, "output_tokens": 0}
