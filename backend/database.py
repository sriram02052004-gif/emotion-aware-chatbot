"""SQLite persistence: short-term context + long-term emotional history."""
import os
import sqlite3
from contextlib import contextmanager

DB_NAME = os.getenv("DB_PATH", "chat_memory.db")


@contextmanager
def _conn():
    conn = sqlite3.connect(DB_NAME)
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with _conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                session_id TEXT,
                role TEXT NOT NULL,
                message TEXT NOT NULL,
                emotion TEXT,
                confidence REAL,
                strategy TEXT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_user_time ON conversations(user_id, id)")


def save_conversation(user_id, role, message, emotion=None, confidence=None,
                      session_id=None, strategy=None):
    with _conn() as conn:
        conn.execute(
            """INSERT INTO conversations
               (user_id, session_id, role, message, emotion, confidence, strategy)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (user_id, session_id, role, message, emotion, confidence, strategy),
        )


def get_last_conversations(user_id, limit=5):
    with _conn() as conn:
        rows = conn.execute(
            """SELECT role, message, emotion FROM conversations
               WHERE user_id = ? ORDER BY id DESC LIMIT ?""",
            (user_id, limit),
        ).fetchall()
    rows = rows[::-1]
    return [{"role": r[0], "message": r[1], "emotion": r[2]} for r in rows]


def get_emotion_history(user_id, limit=20):
    """Emotions of the user's own messages (newest last)."""
    with _conn() as conn:
        rows = conn.execute(
            """SELECT emotion, confidence, timestamp FROM conversations
               WHERE user_id = ? AND role = 'user' AND emotion IS NOT NULL
               ORDER BY id DESC LIMIT ?""",
            (user_id, limit),
        ).fetchall()
    rows = rows[::-1]
    return [{"emotion": r[0], "confidence": r[1], "timestamp": r[2]} for r in rows]


def clear_user(user_id):
    with _conn() as conn:
        conn.execute("DELETE FROM conversations WHERE user_id = ?", (user_id,))
