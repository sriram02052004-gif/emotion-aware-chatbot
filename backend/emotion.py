"""Transformer-based emotion detection (j-hartmann/emotion-english-distilroberta-base)."""
import os

CONFIDENCE_THRESHOLD = float(os.getenv("EMOTION_CONFIDENCE_THRESHOLD", "0.45"))
MODEL_NAME = "j-hartmann/emotion-english-distilroberta-base"

emotion_classifier = None


def get_emotion_classifier():
    global emotion_classifier
    if emotion_classifier is None:
        from transformers import pipeline
        emotion_classifier = pipeline("text-classification", model=MODEL_NAME)
    return emotion_classifier


def detect_emotion(text):
    """Returns {"emotion": label, "confidence": float}. Falls back to neutral
    when confidence is below threshold or the model is unavailable."""
    try:
        classifier = get_emotion_classifier()
        top = classifier(text[:512])[0]
        label, score = top["label"].lower(), round(float(top["score"]), 3)
    except Exception:
        return {"emotion": "neutral", "confidence": 0.0}
    if score < CONFIDENCE_THRESHOLD:
        return {"emotion": "neutral", "confidence": score}
    return {"emotion": label, "confidence": score}
