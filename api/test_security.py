import os
import sqlite3
import sys
import tempfile
import threading
import time

sys.path.insert(0, os.path.dirname(__file__))

from db import (
    claim_event,
    complete_event,
    complete_checkout_event,
    consume_daily_usage,
    count_abuse_events,
    create_key,
    fail_event,
    get_key,
    init_db,
    log_key_ip,
    record_abuse_event,
)


def _temp_db():
    handle = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    handle.close()
    return handle.name


def test_production_database_has_no_known_seed_keys():
    path = _temp_db()
    try:
        conn = init_db(path)
        assert os.stat(path).st_mode & 0o777 == 0o600
        assert get_key(conn, "dsgvo_test_key_001") is None
        assert get_key(conn, "dsgvo_demo_key_readonly") is None
        conn.close()
    finally:
        os.unlink(path)


def test_test_keys_require_explicit_opt_in():
    path = _temp_db()
    try:
        conn = init_db(path, seed_test_keys=True)
        assert get_key(conn, "dsgvo_test_key_001") is not None
        conn.close()
    finally:
        os.unlink(path)


def test_abuse_tracking_stores_only_fingerprints():
    path = _temp_db()
    try:
        conn = init_db(path)
        key_ref = "key-ref-not-a-secret"
        ip_ref = "ip-ref-not-an-address"
        assert log_key_ip(conn, key_ref, ip_ref) == 1
        columns = {
            row[1]
            for row in conn.execute("PRAGMA table_info(key_ip_log_v2)").fetchall()
        }
        assert "api_key" not in columns
        assert "ip" not in columns
        assert {"key_fingerprint", "ip_fingerprint"} <= columns
        stored = conn.execute(
            "SELECT key_fingerprint, ip_fingerprint FROM key_ip_log_v2"
        ).fetchone()
        assert tuple(stored) == (key_ref, ip_ref)
        conn.close()
    finally:
        os.unlink(path)


def test_webhook_claims_and_key_creation_are_idempotent():
    path = _temp_db()
    try:
        conn = init_db(path)
        first_claim = claim_event(conn, "evt_1", "checkout.session.completed")
        assert first_claim
        assert claim_event(conn, "evt_1", "checkout.session.completed") is None
        conn.execute(
            "UPDATE webhook_events SET claimed_at = datetime('now', '-11 minutes') "
            "WHERE event_id = 'evt_1'"
        )
        conn.commit()
        stale_claim = claim_event(conn, "evt_1", "checkout.session.completed")
        assert stale_claim
        fail_event(conn, "evt_1", stale_claim)
        retry_claim = claim_event(conn, "evt_1", "checkout.session.completed")
        assert retry_claim
        complete_event(conn, "evt_1", retry_claim)
        assert claim_event(conn, "evt_1", "checkout.session.completed") is None

        checkout_claim = claim_event(conn, "evt_checkout", "checkout.session.completed")
        assert checkout_claim
        first = create_key(conn, "customer@example.invalid", "cus_1", "sub_1")
        second = create_key(conn, "customer@example.invalid", "cus_1", "sub_1")
        assert first == second
        stored_pending = conn.execute(
            "SELECT key, key_hash FROM api_keys WHERE stripe_subscription_id = 'sub_1'"
        ).fetchone()
        assert stored_pending["key"] == f"pending:{first}"
        assert stored_pending["key_hash"] != first
        complete_checkout_event(conn, "evt_checkout", first, checkout_claim)
        stored_final = conn.execute(
            "SELECT key, key_hash FROM api_keys WHERE stripe_subscription_id = 'sub_1'"
        ).fetchone()
        assert first not in stored_final["key"]
        assert stored_final["key"].startswith("sha256:")
        assert get_key(conn, first) is not None
        assert conn.execute(
            "SELECT COUNT(*) FROM api_keys WHERE stripe_subscription_id = 'sub_1'"
        ).fetchone()[0] == 1
        conn.close()
    finally:
        os.unlink(path)


def test_usage_and_abuse_limits_are_persistent():
    path = _temp_db()
    try:
        conn = init_db(path)
        assert consume_daily_usage(conn, "key-ref")[0] == 1
        assert consume_daily_usage(conn, "key-ref")[0] == 2
        now = int(time.time())
        record_abuse_event(conn, "request", "ip-ref", now)
        conn.close()

        reopened = init_db(path)
        assert consume_daily_usage(reopened, "key-ref")[0] == 3
        assert count_abuse_events(reopened, "request", "ip-ref", now - 1) == 1
        reopened.close()
    finally:
        os.unlink(path)


def test_parallel_webhook_claim_has_single_winner():
    path = _temp_db()
    try:
        init_db(path).close()
        results = []
        lock = threading.Lock()

        def worker():
            conn = init_db(path)
            claimed = claim_event(conn, "evt_parallel", "checkout.session.completed")
            conn.close()
            with lock:
                results.append(claimed)

        threads = [threading.Thread(target=worker) for _ in range(8)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        assert sum(value is not None for value in results) == 1
        assert results.count(None) == 7
    finally:
        os.unlink(path)


def test_legacy_plaintext_key_is_hashed_without_breaking_code_rollback():
    path = _temp_db()
    legacy_key = "legacy-secret-key-value"
    try:
        conn = init_db(path)
        conn.execute(
            "INSERT INTO api_keys (key, kunde_email, limit_tag) VALUES (?, ?, ?)",
            (legacy_key, "legacy@example.invalid", 10),
        )
        conn.commit()
        conn.close()

        migrated = init_db(path)
        row = migrated.execute(
            "SELECT key, key_hash, key_prefix FROM api_keys "
            "WHERE kunde_email = 'legacy@example.invalid'"
        ).fetchone()
        assert row["key"] == legacy_key
        assert row["key_hash"]
        assert row["key_prefix"] == legacy_key[:12]
        assert get_key(migrated, legacy_key) is not None
        migrated.close()
    finally:
        os.unlink(path)


if __name__ == "__main__":
    test_production_database_has_no_known_seed_keys()
    test_test_keys_require_explicit_opt_in()
    test_abuse_tracking_stores_only_fingerprints()
    test_webhook_claims_and_key_creation_are_idempotent()
    test_usage_and_abuse_limits_are_persistent()
    test_parallel_webhook_claim_has_single_winner()
    test_legacy_plaintext_key_is_hashed_without_breaking_code_rollback()
    print("Alle Security-Tests bestanden.")
