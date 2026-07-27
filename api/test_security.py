import os
import sqlite3
import sys
import tempfile

sys.path.insert(0, os.path.dirname(__file__))

from db import (
    claim_event,
    complete_event,
    create_key,
    fail_event,
    get_key,
    init_db,
    log_key_ip,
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
        assert claim_event(conn, "evt_1", "checkout.session.completed") is True
        assert claim_event(conn, "evt_1", "checkout.session.completed") is False
        conn.execute(
            "UPDATE webhook_events SET claimed_at = datetime('now', '-11 minutes') "
            "WHERE event_id = 'evt_1'"
        )
        conn.commit()
        assert claim_event(conn, "evt_1", "checkout.session.completed") is True
        fail_event(conn, "evt_1")
        assert claim_event(conn, "evt_1", "checkout.session.completed") is True
        complete_event(conn, "evt_1")
        assert claim_event(conn, "evt_1", "checkout.session.completed") is False

        first = create_key(conn, "customer@example.invalid", "cus_1", "sub_1")
        second = create_key(conn, "customer@example.invalid", "cus_1", "sub_1")
        assert first == second
        assert conn.execute(
            "SELECT COUNT(*) FROM api_keys WHERE stripe_subscription_id = 'sub_1'"
        ).fetchone()[0] == 1
        conn.close()
    finally:
        os.unlink(path)


if __name__ == "__main__":
    test_production_database_has_no_known_seed_keys()
    test_test_keys_require_explicit_opt_in()
    test_abuse_tracking_stores_only_fingerprints()
    test_webhook_claims_and_key_creation_are_idempotent()
    print("Alle Security-Tests bestanden.")
