import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(__file__))
from db import init_db, get_key, create_key, deactivate_key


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


if __name__ == "__main__":
    test_init_seeds()
    test_create_and_get()
    test_deactivate()
    test_unknown_key()
    print("All database tests passed.")
