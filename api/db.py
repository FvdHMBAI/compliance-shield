import secrets
import sqlite3
from datetime import datetime, timezone

DB_PATH = "/data/shield.db"


def init_db(path: str = DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("""
        CREATE TABLE IF NOT EXISTS api_keys (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            key TEXT UNIQUE NOT NULL,
            kunde_email TEXT NOT NULL,
            stripe_customer_id TEXT,
            stripe_subscription_id TEXT,
            limit_tag INTEGER DEFAULT 1000,
            aktiv INTEGER DEFAULT 1,
            erstellt_am TEXT DEFAULT (datetime('now')),
            deaktiviert_am TEXT
        )
    """)
    for key, info in [
        ("dsgvo_test_key_001", {"email": "test@internal", "limit": 10000}),
        ("dsgvo_demo_key_readonly", {"email": "demo@internal", "limit": 100}),
    ]:
        conn.execute(
            "INSERT OR IGNORE INTO api_keys (key, kunde_email, limit_tag) VALUES (?, ?, ?)",
            (key, info["email"], info["limit"]),
        )
    conn.commit()
    return conn


def get_key(conn: sqlite3.Connection, key_str: str) -> dict | None:
    row = conn.execute(
        "SELECT key, kunde_email, limit_tag, aktiv FROM api_keys WHERE key = ?",
        (key_str,),
    ).fetchone()
    if not row or not row["aktiv"]:
        return None
    return {"key": row["key"], "kunde": row["kunde_email"], "limit": row["limit_tag"]}


def create_key(conn: sqlite3.Connection, email: str, stripe_customer_id: str, stripe_subscription_id: str, limit_tag: int = 1000) -> str:
    key = f"dsgvo_sk_live_{secrets.token_hex(16)}"
    conn.execute(
        "INSERT INTO api_keys (key, kunde_email, stripe_customer_id, stripe_subscription_id, limit_tag) VALUES (?, ?, ?, ?, ?)",
        (key, email, stripe_customer_id, stripe_subscription_id, limit_tag),
    )
    conn.commit()
    return key


def deactivate_key(conn: sqlite3.Connection, stripe_subscription_id: str) -> bool:
    now = datetime.now(timezone.utc).isoformat()
    cur = conn.execute(
        "UPDATE api_keys SET aktiv = 0, deaktiviert_am = ? WHERE stripe_subscription_id = ? AND aktiv = 1",
        (now, stripe_subscription_id),
    )
    conn.commit()
    return cur.rowcount > 0
