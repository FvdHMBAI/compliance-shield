import os
import secrets
import sqlite3
import threading
from datetime import datetime, timedelta, timezone

DB_PATH = "/data/shield.db"
_WEBHOOK_LOCK = threading.Lock()


def init_db(path: str = DB_PATH, seed_test_keys: bool = False) -> sqlite3.Connection:
    conn = sqlite3.connect(path, check_same_thread=False)
    if path != ":memory:":
        os.chmod(path, 0o600)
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
    conn.execute("""
        CREATE TABLE IF NOT EXISTS webhook_events (
            event_id TEXT PRIMARY KEY,
            event_type TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'processing',
            claimed_at TEXT NOT NULL DEFAULT (datetime('now')),
            verarbeitet_am TEXT
        )
    """)
    columns = {row["name"] for row in conn.execute("PRAGMA table_info(webhook_events)")}
    if "status" not in columns:
        conn.execute("ALTER TABLE webhook_events ADD COLUMN status TEXT NOT NULL DEFAULT 'completed'")
    if "claimed_at" not in columns:
        conn.execute("ALTER TABLE webhook_events ADD COLUMN claimed_at TEXT")
        conn.execute(
            "UPDATE webhook_events SET claimed_at = COALESCE(verarbeitet_am, datetime('now')) "
            "WHERE claimed_at IS NULL"
        )
    conn.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_api_keys_subscription "
        "ON api_keys(stripe_subscription_id) WHERE stripe_subscription_id IS NOT NULL"
    )
    conn.execute("""
        CREATE TABLE IF NOT EXISTS key_ip_log_v2 (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            key_fingerprint TEXT NOT NULL,
            ip_fingerprint TEXT NOT NULL,
            tag TEXT NOT NULL,
            aufrufe INTEGER DEFAULT 1,
            UNIQUE(key_fingerprint, ip_fingerprint, tag)
        )
    """)
    if seed_test_keys:
        for key, info in [
            ("dsgvo_test_key_001", {"email": "test@internal", "limit": 10000}),
            ("dsgvo_demo_key_readonly", {"email": "demo@internal", "limit": 100}),
        ]:
            conn.execute(
                "INSERT OR IGNORE INTO api_keys (key, kunde_email, limit_tag) VALUES (?, ?, ?)",
                (key, info["email"], info["limit"]),
            )
    fingerprint_cutoff = (
        datetime.now(timezone.utc) - timedelta(days=7)
    ).strftime("%Y-%m-%d")
    conn.execute(
        "DELETE FROM key_ip_log_v2 WHERE tag < ?",
        (fingerprint_cutoff,),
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
    existing = conn.execute(
        "SELECT key FROM api_keys WHERE stripe_subscription_id = ?",
        (stripe_subscription_id,),
    ).fetchone()
    if existing:
        return existing["key"]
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


def reactivate_key(conn: sqlite3.Connection, stripe_subscription_id: str) -> bool:
    cur = conn.execute(
        "UPDATE api_keys SET aktiv = 1, deaktiviert_am = NULL WHERE stripe_subscription_id = ? AND aktiv = 0",
        (stripe_subscription_id,),
    )
    conn.commit()
    return cur.rowcount > 0


def claim_event(conn: sqlite3.Connection, event_id: str, event_type: str) -> bool:
    """Reserviert ein Stripe-Event atomar; fehlgeschlagene Events sind wiederholbar."""
    with _WEBHOOK_LOCK, conn:
        inserted = conn.execute(
            "INSERT OR IGNORE INTO webhook_events (event_id, event_type, status, claimed_at) "
            "VALUES (?, ?, 'processing', datetime('now'))",
            (event_id, event_type),
        )
        if inserted.rowcount == 1:
            return True
        reclaimed = conn.execute(
            "UPDATE webhook_events SET status = 'processing', claimed_at = datetime('now'), "
            "verarbeitet_am = NULL WHERE event_id = ? AND (status = 'failed' OR "
            "(status = 'processing' AND claimed_at < datetime('now', '-10 minutes')))",
            (event_id,),
        )
        return reclaimed.rowcount == 1


def complete_event(conn: sqlite3.Connection, event_id: str):
    conn.execute(
        "UPDATE webhook_events SET status = 'completed', verarbeitet_am = datetime('now') WHERE event_id = ?",
        (event_id,),
    )
    conn.commit()


def fail_event(conn: sqlite3.Connection, event_id: str):
    conn.execute("UPDATE webhook_events SET status = 'failed' WHERE event_id = ?", (event_id,))
    conn.commit()


def log_key_ip(conn: sqlite3.Connection, key_fingerprint: str, ip_fingerprint: str) -> int:
    """Zählt pseudonymisierte Key-/IP-Paare pro Kalendertag."""
    tag = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    conn.execute(
        "INSERT INTO key_ip_log_v2 (key_fingerprint, ip_fingerprint, tag) VALUES (?, ?, ?) "
        "ON CONFLICT(key_fingerprint, ip_fingerprint, tag) DO UPDATE SET aufrufe = aufrufe + 1",
        (key_fingerprint, ip_fingerprint, tag),
    )
    conn.commit()
    row = conn.execute(
        "SELECT COUNT(DISTINCT ip_fingerprint) as cnt FROM key_ip_log_v2 "
        "WHERE key_fingerprint = ? AND tag = ?",
        (key_fingerprint, tag),
    ).fetchone()
    return row["cnt"] if row else 1
