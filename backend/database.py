"""
SQLite database layer for session and event persistence.
"""

import sqlite3
import json
import logging
from datetime import datetime
from typing import Optional
from config import DB_PATH

logger = logging.getLogger(__name__)


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db():
    """Initialize database tables."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id TEXT PRIMARY KEY,
            email TEXT UNIQUE NOT NULL,
            hashed_password TEXT NOT NULL,
            name TEXT,
            created_at TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            id TEXT PRIMARY KEY,
            user_id TEXT,
            candidate_name TEXT DEFAULT 'Unknown',
            start_time TEXT NOT NULL,
            end_time TEXT,
            final_risk_score REAL DEFAULT 0,
            flags TEXT DEFAULT '[]',
            status TEXT DEFAULT 'active',
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            timestamp REAL NOT NULL,
            event_type TEXT NOT NULL,
            description TEXT NOT NULL,
            severity TEXT DEFAULT 'low',
            details TEXT DEFAULT '{}',
            FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE CASCADE
        )
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_events_session
        ON events(session_id, timestamp)
    """)

    # We might need to migrate the sessions table if it already exists to add user_id
    try:
        cursor.execute("ALTER TABLE sessions ADD COLUMN user_id TEXT REFERENCES users(id) ON DELETE CASCADE")
    except sqlite3.OperationalError:
        pass  # Column already exists

    conn.commit()
    conn.close()
    logger.info("Database initialized at %s", DB_PATH)

# ─── User CRUD ──────────────────────────────────────────

def create_user(user_id: str, email: str, hashed_password: str, name: str) -> dict:
    conn = get_connection()
    now = datetime.utcnow().isoformat()
    conn.execute(
        "INSERT INTO users (id, email, hashed_password, name, created_at) VALUES (?, ?, ?, ?, ?)",
        (user_id, email, hashed_password, name, now),
    )
    conn.commit()
    conn.close()
    return {"id": user_id, "email": email, "name": name, "created_at": now}

def get_user_by_email(email: str) -> Optional[dict]:
    conn = get_connection()
    row = conn.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
    conn.close()
    return dict(row) if row else None

def get_user_by_id(user_id: str) -> Optional[dict]:
    conn = get_connection()
    row = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


# ─── Session CRUD ───────────────────────────────────────

def create_session(session_id: str, candidate_name: str = "Unknown", user_id: str = None) -> dict:
    conn = get_connection()
    now = datetime.utcnow().isoformat()
    conn.execute(
        "INSERT INTO sessions (id, user_id, candidate_name, start_time) VALUES (?, ?, ?, ?)",
        (session_id, user_id, candidate_name, now),
    )
    conn.commit()
    conn.close()
    logger.info("Session created: %s for user: %s", session_id, user_id)
    return {"id": session_id, "user_id": user_id, "candidate_name": candidate_name, "start_time": now}


def end_session(session_id: str, risk_score: float, flags: list) -> dict:
    conn = get_connection()
    now = datetime.utcnow().isoformat()
    conn.execute(
        "UPDATE sessions SET end_time=?, final_risk_score=?, flags=?, status='completed' WHERE id=?",
        (now, risk_score, json.dumps(flags), session_id),
    )
    conn.commit()
    conn.close()
    logger.info("Session ended: %s (score=%.1f)", session_id, risk_score)
    return {"id": session_id, "end_time": now, "risk_score": risk_score}


def get_session(session_id: str) -> Optional[dict]:
    conn = get_connection()
    row = conn.execute("SELECT * FROM sessions WHERE id=?", (session_id,)).fetchone()
    conn.close()
    if row:
        result = dict(row)
        result["flags"] = json.loads(result.get("flags") or "[]")
        return result
    return None


def get_all_sessions(user_id: str = None) -> list:
    conn = get_connection()
    if user_id:
        rows = conn.execute("SELECT * FROM sessions WHERE user_id=? ORDER BY start_time DESC", (user_id,)).fetchall()
    else:
        rows = conn.execute("SELECT * FROM sessions ORDER BY start_time DESC").fetchall()
    conn.close()
    results = []
    for row in rows:
        r = dict(row)
        r["flags"] = json.loads(r.get("flags") or "[]")
        results.append(r)
    return results


# ─── Event CRUD ─────────────────────────────────────────

def add_event(session_id: str, timestamp: float, event_type: str,
              description: str, severity: str = "low", details: dict = None):
    conn = get_connection()
    conn.execute(
        "INSERT INTO events (session_id, timestamp, event_type, description, severity, details) VALUES (?,?,?,?,?,?)",
        (session_id, timestamp, event_type, description, severity, json.dumps(details or {})),
    )
    conn.commit()
    conn.close()


def get_session_events(session_id: str) -> list:
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM events WHERE session_id=? ORDER BY timestamp", (session_id,)
    ).fetchall()
    conn.close()
    results = []
    for row in rows:
        r = dict(row)
        r["details"] = json.loads(r.get("details") or "{}")
        results.append(r)
    return results
