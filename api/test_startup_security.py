"""Fail-closed startup tests in isolated subprocesses."""

import os
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def run_import(overrides: dict[str, str | None]) -> subprocess.CompletedProcess:
    env = os.environ.copy()
    env["PYTHONPATH"] = f"{ROOT / 'api'}:{ROOT / 'engine'}"
    env["SHIELD_DB_PATH"] = str(Path(tempfile.mkdtemp()) / "shield.db")
    env["SHIELD_SECURITY_HASH_KEY"] = "startup-test-hash"
    env["STRIPE_WEBHOOK_SECRET"] = "startup-test-webhook"
    env["SHIELD_ENV"] = "test"
    for key, value in overrides.items():
        if value is None:
            env.pop(key, None)
        else:
            env[key] = value
    return subprocess.run(
        [sys.executable, "-c", "import server"],
        env=env,
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
    )


def test_missing_security_hash_fails():
    result = run_import({"SHIELD_SECURITY_HASH_KEY": None})
    assert result.returncode != 0
    assert "SHIELD_SECURITY_HASH_KEY" in result.stderr


def test_missing_webhook_secret_fails():
    result = run_import({"STRIPE_WEBHOOK_SECRET": None})
    assert result.returncode != 0
    assert "STRIPE_WEBHOOK_SECRET" in result.stderr


def test_seed_keys_fail_outside_test():
    result = run_import({
        "SHIELD_ENV": "production",
        "SHIELD_SEED_TEST_KEYS": "true",
    })
    assert result.returncode != 0
    assert "forbidden" in result.stderr


def test_complete_test_configuration_starts():
    result = run_import({"SHIELD_SEED_TEST_KEYS": "false"})
    assert result.returncode == 0, result.stderr


if __name__ == "__main__":
    test_missing_security_hash_fails()
    test_missing_webhook_secret_fails()
    test_seed_keys_fail_outside_test()
    test_complete_test_configuration_starts()
    print("Alle Startup-Security-Tests bestanden.")
