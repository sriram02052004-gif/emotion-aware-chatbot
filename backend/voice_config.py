"""Per-session voice configuration with bounded silence timeout."""

VOICE_CONFIG = {
    "preset": "balanced",
    "min_silence_ms": 700,
    "max_silence_ms": 1200,
    "silence_timeout_ms": 900,
    "speech_rate": 1.0,
    "pitch": 1.0,
}

VOICE_PRESETS = {
    "balanced":   {"preset": "balanced",   "silence_timeout_ms": 900,  "speech_rate": 1.0,  "pitch": 1.0},
    "aggressive": {"preset": "aggressive", "silence_timeout_ms": 700,  "speech_rate": 1.15, "pitch": 1.0},
    "relaxed":    {"preset": "relaxed",    "silence_timeout_ms": 1200, "speech_rate": 0.9,  "pitch": 0.95},
}


class VoiceOptimizationConfig:
    def __init__(self, preset="balanced"):
        self.config = VOICE_CONFIG.copy()
        if preset in VOICE_PRESETS:
            self.config.update(VOICE_PRESETS[preset])

    def set_silence_timeout(self, ms):
        ms = max(self.config["min_silence_ms"], min(int(ms), self.config["max_silence_ms"]))
        self.config["silence_timeout_ms"] = ms  # store the clamped value
        return ms

    def get_config(self):
        return self.config.copy()
