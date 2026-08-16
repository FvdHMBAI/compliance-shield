import os
import sys
import tempfile
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(__file__))
from db import (init_db, get_key, create_key, deactivate_key,
                consume_daily_usage, release_daily_usage, get_daily_usage,
                USAGE_RETENTION_DAYS)


def test_init_seeds():
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        path = f.name
    try:
        conn = init_db(path, seed_test_keys=True)
        assert get_key(conn, "dsgvo_test_key_001") is not None
        assert get_key(conn, "dsgvo_test_key_001")["limit"] == 10000
        assert get_key(conn, "dsgvo_demo_key_readonly") is not None
        assert get_key(conn, "dsgvo_demo_key_readonly")["limit"] == 100
        conn.close()
    finally:
        os.unlink(path)


def test_create_and_get():
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        path = f.name
    try:
        conn = init_db(path, seed_test_keys=True)
        key = create_key(conn, "test@example.com", "cus_123", "sub_123", 1000)
        assert key.startswith("dsgvo_sk_live_")
        assert len(key) == 46
        info = get_key(conn, key)
        assert info is not None
        assert info["kunde"] == "test@example.com"
        assert info["limit"] == 1000
        conn.close()
    finally:
        os.unlink(path)


def test_deactivate():
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        path = f.name
    try:
        conn = init_db(path, seed_test_keys=True)
        key = create_key(conn, "test@example.com", "cus_123", "sub_456", 1000)
        assert get_key(conn, key) is not None
        assert deactivate_key(conn, "sub_456") is True
        assert get_key(conn, key) is None
        assert deactivate_key(conn, "sub_456") is False
        conn.close()
    finally:
        os.unlink(path)


def test_unknown_key():
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        path = f.name
    try:
        conn = init_db(path, seed_test_keys=True)
        assert get_key(conn, "nonexistent_key") is None
        conn.close()
    finally:
        os.unlink(path)


def test_usage_counters_expire():
    """usage_daily must not grow without bound; it is the billing counter."""
    def day(offset: int) -> str:
        return (datetime.now(timezone.utc) - timedelta(days=offset)).strftime("%Y-%m-%d")

    stale = day(USAGE_RETENTION_DAYS + 1)
    kept = day(USAGE_RETENTION_DAYS - 1)
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        path = f.name
    try:
        conn = init_db(path)
        conn.executemany(
            "INSERT INTO usage_daily (key_fingerprint, tag, calls) VALUES (?, ?, 1)",
            [("fingerprint", stale), ("fingerprint", kept)],
        )
        conn.commit()

        consume_daily_usage(conn, "fingerprint")
        remaining = {row["tag"] for row in conn.execute("SELECT tag FROM usage_daily")}
        assert stale not in remaining
        assert kept in remaining
        conn.close()

        # The startup sweep covers installations that never see another call.
        conn = init_db(path)
        conn.execute(
            "INSERT INTO usage_daily (key_fingerprint, tag, calls) VALUES (?, ?, 1)",
            ("fingerprint", stale),
        )
        conn.commit()
        conn.close()
        conn = init_db(path)
        assert conn.execute(
            "SELECT 1 FROM usage_daily WHERE tag = ?", (stale,)
        ).fetchone() is None
        conn.close()
    finally:
        os.unlink(path)


def test_released_call_returns_to_the_day_it_was_counted():
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        path = f.name
    try:
        conn = init_db(path)
        calls, tag = consume_daily_usage(conn, "fingerprint")
        assert calls == 1
        assert release_daily_usage(conn, "fingerprint", tag) == 0
        assert get_daily_usage(conn, "fingerprint") == 0

        # A refund aimed at a different day must leave today's counter alone,
        # which is what a request straddling midnight UTC would otherwise do.
        consume_daily_usage(conn, "fingerprint")
        release_daily_usage(conn, "fingerprint", "1999-01-01")
        assert get_daily_usage(conn, "fingerprint") == 1
        conn.close()
    finally:
        os.unlink(path)


if __name__ == "__main__":
    test_init_seeds()
    test_create_and_get()
    test_deactivate()
    test_unknown_key()
    test_usage_counters_expire()
    test_released_call_returns_to_the_day_it_was_counted()
    print("All database tests passed.")
