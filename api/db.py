import os
import hashlib
import secrets
import sqlite3
import threading
from datetime import datetime, timedelta, timezone

DB_PATH = "/data/shield.db"
# Daily call counters are billing evidence, so they follow the audit trail
# instead of the seven-day window used for the pseudonymized abuse tables.
USAGE_RETENTION_DAYS = 90
_WEBHOOK_LOCK = threading.RLock()
_DB_LOCK = threading.RLock()


def _usage_cutoff() -> str:
    return (
        datetime.now(timezone.utc) - timedelta(days=USAGE_RETENTION_DAYS)
    ).strftime("%Y-%m-%d")


def _hash_api_key(key: str) -> str:
    return hashlib.sha256(key.encode("utf-8")).hexdigest()


def init_db(path: str = DB_PATH, seed_test_keys: bool = False) -> sqlite3.Connection:
    conn = sqlite3.connect(path, check_same_thread=False)
    if path != ":memory:":
        os.chmod(path, 0o600)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA busy_timeout=5000")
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
    api_key_columns = {row["name"] for row in conn.execute("PRAGMA table_info(api_keys)")}
    if "key_hash" not in api_key_columns:
        conn.execute("ALTER TABLE api_keys ADD COLUMN key_hash TEXT")
    if "key_prefix" not in api_key_columns:
        conn.execute("ALTER TABLE api_keys ADD COLUMN key_prefix TEXT")
    legacy_rows = conn.execute(
        "SELECT id, key FROM api_keys WHERE key_hash IS NULL OR key_hash = ''"
    ).fetchall()
    for row in legacy_rows:
        plain_key = row["key"].removeprefix("pending:")
        key_hash = _hash_api_key(plain_key)
        conn.execute(
            "UPDATE api_keys SET key = ?, key_hash = ?, key_prefix = ? WHERE id = ?",
            (row["key"], key_hash, plain_key[:12], row["id"]),
        )
    conn.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_api_keys_hash ON api_keys(key_hash)"
    )
    conn.execute("""
        CREATE TABLE IF NOT EXISTS webhook_events (
            event_id TEXT PRIMARY KEY,
            event_type TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'processing',
            claimed_at TEXT NOT NULL DEFAULT (datetime('now')),
            claim_token TEXT,
            verarbeitet_am TEXT
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS usage_daily (
            key_fingerprint TEXT NOT NULL,
            tag TEXT NOT NULL,
            calls INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY(key_fingerprint, tag)
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS abuse_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_type TEXT NOT NULL,
            subject_fingerprint TEXT NOT NULL,
            created_at INTEGER NOT NULL
        )
    """)
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_abuse_events_lookup "
        "ON abuse_events(event_type, subject_fingerprint, created_at)"
    )
    conn.execute("""
        CREATE TABLE IF NOT EXISTS subscription_states (
            subscription_id TEXT PRIMARY KEY,
            status TEXT NOT NULL,
            updated_at TEXT NOT NULL DEFAULT (datetime('now'))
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
    if "claim_token" not in columns:
        conn.execute("ALTER TABLE webhook_events ADD COLUMN claim_token TEXT")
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
            key_hash = _hash_api_key(key)
            conn.execute(
                "INSERT OR IGNORE INTO api_keys "
                "(key, key_hash, key_prefix, kunde_email, limit_tag) VALUES (?, ?, ?, ?, ?)",
                (f"sha256:{key_hash}", key_hash, key[:12], info["email"], info["limit"]),
            )
    fingerprint_cutoff = (
        datetime.now(timezone.utc) - timedelta(days=7)
    ).strftime("%Y-%m-%d")
    conn.execute(
        "DELETE FROM key_ip_log_v2 WHERE tag < ?",
        (fingerprint_cutoff,),
    )
    conn.execute(
        "DELETE FROM abuse_events WHERE created_at < ?",
        (int(datetime.now(timezone.utc).timestamp()) - 7 * 86400,),
    )
    conn.execute("DELETE FROM usage_daily WHERE tag < ?", (_usage_cutoff(),))
    conn.commit()
    return conn


def get_key(conn: sqlite3.Connection, key_str: str) -> dict | None:
    row = conn.execute(
        "SELECT key_hash, key_prefix, kunde_email, limit_tag, aktiv "
        "FROM api_keys WHERE key_hash = ?",
        (_hash_api_key(key_str),),
    ).fetchone()
    if not row or not row["aktiv"]:
        return None
    return {
        "key_ref": row["key_hash"][:24],
        "key_prefix": row["key_prefix"],
        "kunde": row["kunde_email"],
        "limit": row["limit_tag"],
    }


def create_key(conn: sqlite3.Connection, email: str, stripe_customer_id: str, stripe_subscription_id: str, limit_tag: int = 1000) -> str:
    with _DB_LOCK, conn:
        existing = conn.execute(
            "SELECT key FROM api_keys WHERE stripe_subscription_id = ?",
            (stripe_subscription_id,),
        ).fetchone()
        if existing:
            if existing["key"].startswith("pending:"):
                return existing["key"].removeprefix("pending:")
            raise RuntimeError("Subscription already has a delivered API key")
        key = f"dsgvo_sk_live_{secrets.token_hex(16)}"
        key_hash = _hash_api_key(key)
        conn.execute(
            "INSERT INTO api_keys "
            "(key, key_hash, key_prefix, kunde_email, stripe_customer_id, "
            "stripe_subscription_id, limit_tag) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                f"pending:{key}",
                key_hash,
                key[:12],
                email,
                stripe_customer_id,
                stripe_subscription_id,
                limit_tag,
            ),
        )
        return key


def complete_checkout_event(
    conn: sqlite3.Connection, event_id: str, api_key: str, claim_token: str
):
    """Erase the plaintext key and complete the Stripe event atomically."""
    key_hash = _hash_api_key(api_key)
    with _DB_LOCK, conn:
        updated = conn.execute(
            "UPDATE api_keys SET key = ? WHERE key_hash = ? AND key = ?",
            (f"sha256:{key_hash}", key_hash, f"pending:{api_key}"),
        )
        if updated.rowcount != 1:
            raise RuntimeError("Pending API key could not be finalized")
        completed = conn.execute(
            "UPDATE webhook_events SET status = 'completed', "
            "verarbeitet_am = datetime('now') WHERE event_id = ? AND status = 'processing' "
            "AND claim_token = ?",
            (event_id, claim_token),
        )
        if completed.rowcount != 1:
            raise RuntimeError("Checkout event could not be completed")


def fail_checkout_event(
    conn: sqlite3.Connection, event_id: str, api_key: str | None, claim_token: str
):
    """Remove undelivered plaintext keys before a safe retry."""
    with _DB_LOCK, conn:
        if api_key:
            key_hash = _hash_api_key(api_key)
            conn.execute(
                "DELETE FROM api_keys WHERE key_hash = ? AND key = ?",
                (key_hash, f"pending:{api_key}"),
            )
        conn.execute(
            "UPDATE webhook_events SET status = 'failed', "
            "verarbeitet_am = datetime('now') WHERE event_id = ? AND claim_token = ?",
            (event_id, claim_token),
        )


def deactivate_key(conn: sqlite3.Connection, stripe_subscription_id: str) -> bool:
    now = datetime.now(timezone.utc).isoformat()
    with _DB_LOCK, conn:
        cur = conn.execute(
            "UPDATE api_keys SET aktiv = 0, deaktiviert_am = ? "
            "WHERE stripe_subscription_id = ? AND aktiv = 1",
            (now, stripe_subscription_id),
        )
        return cur.rowcount > 0


def reactivate_key(conn: sqlite3.Connection, stripe_subscription_id: str) -> bool:
    with _DB_LOCK, conn:
        cur = conn.execute(
            "UPDATE api_keys SET aktiv = 1, deaktiviert_am = NULL "
            "WHERE stripe_subscription_id = ? AND aktiv = 0",
            (stripe_subscription_id,),
        )
        return cur.rowcount > 0


def set_subscription_state(conn: sqlite3.Connection, subscription_id: str, status: str):
    with _DB_LOCK, conn:
        conn.execute(
            "INSERT INTO subscription_states (subscription_id, status, updated_at) "
            "VALUES (?, ?, datetime('now')) ON CONFLICT(subscription_id) DO UPDATE SET "
            "status = excluded.status, updated_at = excluded.updated_at",
            (subscription_id, status),
        )


def get_subscription_state(conn: sqlite3.Connection, subscription_id: str) -> str | None:
    with _DB_LOCK:
        row = conn.execute(
            "SELECT status FROM subscription_states WHERE subscription_id = ?",
            (subscription_id,),
        ).fetchone()
        return row["status"] if row else None


def claim_event(conn: sqlite3.Connection, event_id: str, event_type: str) -> str | None:
    """Reserviert ein Stripe-Event atomar; fehlgeschlagene Events sind wiederholbar."""
    claim_token = secrets.token_hex(16)
    with _WEBHOOK_LOCK, _DB_LOCK, conn:
        inserted = conn.execute(
            "INSERT OR IGNORE INTO webhook_events "
            "(event_id, event_type, status, claimed_at, claim_token) "
            "VALUES (?, ?, 'processing', datetime('now'), ?)",
            (event_id, event_type, claim_token),
        )
        if inserted.rowcount == 1:
            return claim_token
        reclaimed = conn.execute(
            "UPDATE webhook_events SET status = 'processing', claimed_at = datetime('now'), "
            "claim_token = ?, verarbeitet_am = NULL WHERE event_id = ? AND (status = 'failed' OR "
            "(status = 'processing' AND claimed_at < datetime('now', '-10 minutes')))",
            (claim_token, event_id),
        )
        return claim_token if reclaimed.rowcount == 1 else None


def complete_event(conn: sqlite3.Connection, event_id: str, claim_token: str):
    with _DB_LOCK, conn:
        conn.execute(
            "UPDATE webhook_events SET status = 'completed', "
            "verarbeitet_am = datetime('now') WHERE event_id = ? AND claim_token = ?",
            (event_id, claim_token),
        )


def fail_event(conn: sqlite3.Connection, event_id: str, claim_token: str):
    with _DB_LOCK, conn:
        conn.execute(
            "UPDATE webhook_events SET status = 'failed' "
            "WHERE event_id = ? AND status = 'processing' AND claim_token = ?",
            (event_id, claim_token),
        )


def log_key_ip(conn: sqlite3.Connection, key_fingerprint: str, ip_fingerprint: str) -> int:
    """Count pseudonymized key/IP pairs per calendar day."""
    tag = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    with _DB_LOCK, conn:
        conn.execute(
            "INSERT INTO key_ip_log_v2 (key_fingerprint, ip_fingerprint, tag) VALUES (?, ?, ?) "
            "ON CONFLICT(key_fingerprint, ip_fingerprint, tag) DO UPDATE SET aufrufe = aufrufe + 1",
            (key_fingerprint, ip_fingerprint, tag),
        )
        conn.execute(
            "DELETE FROM key_ip_log_v2 WHERE tag < date('now', '-7 days')"
        )
        row = conn.execute(
            "SELECT COUNT(DISTINCT ip_fingerprint) as cnt FROM key_ip_log_v2 "
            "WHERE key_fingerprint = ? AND tag = ?",
            (key_fingerprint, tag),
        ).fetchone()
        return row["cnt"] if row else 1


def consume_daily_usage(conn: sqlite3.Connection, key_fingerprint: str) -> tuple[int, str]:
    """Count one call and return the new total together with the day it landed on."""
    tag = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    with _DB_LOCK, conn:
        row = conn.execute(
            "INSERT INTO usage_daily (key_fingerprint, tag, calls) VALUES (?, ?, 1) "
            "ON CONFLICT(key_fingerprint, tag) DO UPDATE SET calls = calls + 1 "
            "RETURNING calls",
            (key_fingerprint, tag),
        ).fetchone()
        calls = int(row["calls"])
        if calls == 1:
            # There is no index on tag alone, so the sweep scans the table.
            # Running it on the first call of a key's day keeps it out of the
            # hot path while still bounding the table on any live instance.
            conn.execute("DELETE FROM usage_daily WHERE tag < ?", (_usage_cutoff(),))
        return calls, tag


def release_daily_usage(conn: sqlite3.Connection, key_fingerprint: str, tag: str) -> int:
    """Give back a call that was counted but never answered.

    The caller passes the day the call was counted on, because a request that
    straddles midnight UTC would otherwise refund a row that does not exist.
    """
    with _DB_LOCK, conn:
        row = conn.execute(
            "UPDATE usage_daily SET calls = MAX(calls - 1, 0) "
            "WHERE key_fingerprint = ? AND tag = ? RETURNING calls",
            (key_fingerprint, tag),
        ).fetchone()
        return int(row["calls"]) if row else 0


def get_daily_usage(conn: sqlite3.Connection, key_fingerprint: str) -> int:
    tag = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    with _DB_LOCK:
        row = conn.execute(
            "SELECT calls FROM usage_daily WHERE key_fingerprint = ? AND tag = ?",
            (key_fingerprint, tag),
        ).fetchone()
        return int(row["calls"]) if row else 0


def record_abuse_event(
    conn: sqlite3.Connection,
    event_type: str,
    subject_fingerprint: str,
    created_at: int,
) -> None:
    with _DB_LOCK, conn:
        conn.execute(
            "INSERT INTO abuse_events (event_type, subject_fingerprint, created_at) "
            "VALUES (?, ?, ?)",
            (event_type, subject_fingerprint, created_at),
        )
        conn.execute(
            "DELETE FROM abuse_events WHERE created_at < ?",
            (created_at - 7 * 86400,),
        )


def count_abuse_events(
    conn: sqlite3.Connection,
    event_type: str,
    subject_fingerprint: str,
    since: int,
) -> int:
    with _DB_LOCK:
        row = conn.execute(
            "SELECT COUNT(*) AS count FROM abuse_events "
            "WHERE event_type = ? AND subject_fingerprint = ? AND created_at >= ?",
            (event_type, subject_fingerprint, since),
        ).fetchone()
        return int(row["count"])


def consume_abuse_event(
    conn: sqlite3.Connection,
    event_type: str,
    subject_fingerprint: str,
    created_at: int,
    window_seconds: int,
) -> int:
    with _DB_LOCK, conn:
        conn.execute(
            "INSERT INTO abuse_events (event_type, subject_fingerprint, created_at) "
            "VALUES (?, ?, ?)",
            (event_type, subject_fingerprint, created_at),
        )
        row = conn.execute(
            "SELECT COUNT(*) AS count FROM abuse_events WHERE event_type = ? "
            "AND subject_fingerprint = ? AND created_at >= ?",
            (event_type, subject_fingerprint, created_at - window_seconds),
        ).fetchone()
        conn.execute(
            "DELETE FROM abuse_events WHERE created_at < ?",
            (created_at - 7 * 86400,),
        )
        return int(row["count"])
