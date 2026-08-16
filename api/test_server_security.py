"""Adversarial API tests. Uses only synthetic data and an isolated database."""

import asyncio
import hashlib
import hmac
import json
import mimetypes
import os
import shutil
import tempfile
import threading
import time
from pathlib import Path
from urllib.parse import unquote


TEST_ROOT = tempfile.mkdtemp(prefix="shield-server-security-")
os.environ["SHIELD_DB_PATH"] = str(Path(TEST_ROOT) / "shield.db")
os.environ["SHIELD_SECURITY_HASH_KEY"] = "isolated-test-hash-key"
os.environ["STRIPE_WEBHOOK_SECRET"] = "isolated-test-webhook-secret"
os.environ["SHIELD_ENV"] = "test"
os.environ["SHIELD_TRUST_PROXY_HEADERS"] = "true"
os.environ["SHIELD_TRUSTED_PROXY_IPS"] = "testclient"
os.environ["SHIELD_ALLOWED_ORIGINS"] = "https://allowed.example"

import httpx

import server
from db import claim_event, complete_checkout_event, create_key


server.AUDIT_LOG = str(Path(TEST_ROOT) / "logs" / "audit.log")
server.SECURITY_LOG = str(Path(TEST_ROOT) / "logs" / "security.log")
Path(server.AUDIT_LOG).parent.mkdir(parents=True, exist_ok=True)


class IsolatedASGIClient:
    def request(self, method: str, path: str, **kwargs) -> httpx.Response:
        raise_app_exceptions = kwargs.pop("raise_app_exceptions", False)

        async def run() -> httpx.Response:
            transport = httpx.ASGITransport(
                app=server.app,
                raise_app_exceptions=raise_app_exceptions,
                client=("testclient", 123),
            )
            async with httpx.AsyncClient(
                transport=transport,
                base_url="https://shield.test",
            ) as async_client:
                return await async_client.request(method, path, **kwargs)

        return asyncio.run(run())

    def get(self, path: str, **kwargs) -> httpx.Response:
        return self.request("GET", path, **kwargs)

    def post(self, path: str, **kwargs) -> httpx.Response:
        return self.request("POST", path, **kwargs)

    def options(self, path: str, **kwargs) -> httpx.Response:
        return self.request("OPTIONS", path, **kwargs)


client = IsolatedASGIClient()


def ip_headers(ip: str, key: str | None = None) -> dict[str, str]:
    headers = {"X-Forwarded-For": ip}
    if key:
        headers["Authorization"] = f"Bearer {key}"
    return headers


def create_active_key(subscription: str, limit: int = 1000) -> str:
    event_id = f"evt_setup_{subscription}"
    claim_token = claim_event(server.db_conn, event_id, "checkout.session.completed")
    assert claim_token
    key = create_key(
        server.db_conn,
        "synthetic@example.invalid",
        f"cus_{subscription}",
        subscription,
        limit,
    )
    complete_checkout_event(server.db_conn, event_id, key, claim_token)
    return key


def stripe_signature(payload: bytes) -> str:
    timestamp = int(time.time())
    signed = f"{timestamp}.".encode() + payload
    digest = hmac.new(
        os.environ["STRIPE_WEBHOOK_SECRET"].encode(),
        signed,
        hashlib.sha256,
    ).hexdigest()
    return f"t={timestamp},v1={digest}"


def test_health_and_request_size():
    response = client.get("/v2/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["countries"] == list(server.LAENDER_MODULE.keys())
    oversized = client.post(
        "/v2/classify",
        content=b"x" * 65537,
        headers={"Content-Type": "application/json", "X-Forwarded-For": "198.51.100.1"},
    )
    assert oversized.status_code == 413

    async def chunked_request() -> httpx.Response:
        async def chunks():
            yield b"x" * 40000
            yield b"x" * 40000

        transport = httpx.ASGITransport(
            app=server.app,
            raise_app_exceptions=False,
            client=("testclient", 123),
        )
        async with httpx.AsyncClient(
            transport=transport,
            base_url="https://shield.test",
        ) as async_client:
            return await async_client.post(
                "/v2/classify",
                content=chunks(),
                headers={
                    "Content-Type": "application/json",
                    "X-Forwarded-For": "198.51.100.2",
                },
            )

    assert asyncio.run(chunked_request()).status_code == 413


def test_homepage_assets_are_served_without_path_traversal():
    assets_mount = next(route for route in server.app.routes if route.path == "/assets")
    assets = assets_mount.app
    asset_root = (Path(server.__file__).parent / "assets").resolve()
    assert [Path(directory).resolve() for directory in assets.all_directories] == [asset_root]

    video = asset_root / "gdpr-shield-product-demo.mp4"
    assert video.stat().st_size > 1_000_000
    assert mimetypes.guess_type(video.name)[0] == "video/mp4"

    poster = asset_root / "gdpr-shield-product-demo-poster.jpg"
    assert poster.stat().st_size > 10_000
    assert mimetypes.guess_type(poster.name)[0] == "image/jpeg"

    captions = asset_root / "gdpr-shield-product-demo-en.vtt"
    caption_text = captions.read_text(encoding="utf-8")
    assert mimetypes.guess_type(captions.name)[0] == "text/vtt"
    assert caption_text.startswith("WEBVTT")
    assert "-->" in caption_text

    assert 'src="/assets/gdpr-shield-product-demo-en.vtt"' in server._LANDING_HTML
    assert 'kind="captions"' in server._LANDING_HTML
    assert 'srclang="en"' in server._LANDING_HTML
    assert 'label="English"' in server._LANDING_HTML
    assert " default>" in server._LANDING_HTML

    for path in (
        "../server.py",
        "%2e%2e/server.py",
        "%252e%252e/server.py",
        "..%2fserver.py",
        "%2e%2e%5cserver.py",
    ):
        decoded_path = unquote(unquote(path))
        _full_path, stat_result = assets.lookup_path(decoded_path)
        assert stat_result is None


def test_proxy_chain_uses_nearest_untrusted_hop():
    response = client.post(
        "/v2/classify",
        json={"text": "synthetic"},
        headers={
            "Authorization": "Bearer invalid",
            "X-Forwarded-For": "attacker-value, 198.51.100.20, testclient",
        },
    )
    assert response.status_code == 403
    expected_ref = server._fingerprint("198.51.100.20")
    row = server.db_conn.execute(
        "SELECT subject_fingerprint FROM abuse_events "
        "WHERE event_type = 'failed_auth' ORDER BY id DESC LIMIT 1"
    ).fetchone()
    assert row["subject_fingerprint"] == expected_ref


def test_auth_ban_is_persistent():
    ip = "198.51.100.30"
    for _ in range(server.MAX_FAILED_AUTH_PER_IP):
        assert client.post(
            "/v2/classify",
            json={"text": "synthetic"},
            headers=ip_headers(ip, "invalid"),
        ).status_code == 403
    banned = client.post(
        "/v2/classify",
        json={"text": "synthetic"},
        headers=ip_headers(ip, "invalid"),
    )
    assert banned.status_code == 403
    assert "failed authentication" in banned.json()["detail"]


def test_quota_persists_and_stats_does_not_consume_calls():
    key = create_active_key("sub_quota", limit=2)
    headers = ip_headers("198.51.100.40", key)
    first = client.post(
        "/v2/classify",
        json={"text": "IBAN DE89370400440532013000", "countries": ["de"]},
        headers=headers,
    )
    assert first.status_code == 200
    assert first.json()["level"] == "DETECTED"
    assert "IBAN" in first.json()["categories"]
    assert first.json()["countries"] == ["de"]
    assert "stufe" not in first.json()
    assert "kategorien" not in first.json()
    stats = client.get("/v2/stats", headers=headers)
    assert stats.status_code == 200
    assert stats.json()["today"] == 1
    assert client.post(
        "/v2/classify",
        json={"text": "synthetic", "countries": ["de"]},
        headers=headers,
    ).status_code == 200
    assert client.post(
        "/v2/classify",
        json={"text": "synthetic", "countries": ["de"]},
        headers=headers,
    ).status_code == 429


def test_v1_contract_remains_compatible_during_v2_migration():
    key = create_active_key("sub_legacy_contract", limit=5)
    headers = ip_headers("198.51.100.41", key)
    response = client.post(
        "/v1/classify",
        json={"text": "IBAN DE89370400440532013000", "laender": ["de"]},
        headers=headers,
    )
    assert response.status_code == 200
    assert response.json()["stufe"] == "SICHER"
    assert "IBAN" in response.json()["kategorien"]
    assert response.json()["laender"] == ["de"]
    assert "level" not in response.json()
    tax_response = client.post(
        "/v1/classify",
        json={"text": "Steuer-ID: 65 929 970 489", "laender": ["de"]},
        headers=headers,
    )
    assert tax_response.status_code == 200
    assert "STEUER_ID" in tax_response.json()["kategorien"]
    assert "TAX_ID" not in tax_response.json()["kategorien"]
    mixed_country_response = client.post(
        "/v1/classify",
        json={"text": "Steuer-ID: 65 929 970 489", "laender": ["de", "xx"]},
        headers=headers,
    )
    assert mixed_country_response.status_code == 200
    assert "STEUER_ID" in mixed_country_response.json()["kategorien"]
    credential_response = client.post(
        "/v1/classify",
        json={"text": "token=ghp_ABCDEFghijKLMNopqrSTUVwxyz123456", "laender": ["de"]},
        headers=headers,
    )
    assert credential_response.status_code == 200
    assert "ZUGANGSDATEN" in credential_response.json()["kategorien"]
    stats = client.get("/v1/stats", headers=headers)
    assert stats.status_code == 200
    assert stats.json()["heute"] == 4
    assert stats.json()["laender"] == list(server.LAENDER_MODULE.keys())
    health = client.get("/v1/health")
    assert health.status_code == 200
    assert health.json()["laender"] == list(server.LAENDER_MODULE.keys())
    assert "countries" not in health.json()


def test_v1_legacy_category_map_covers_every_renamed_country_format():
    for country, module in server.LAENDER_MODULE.items():
        current_categories = {name for name, _pattern, _validator in module.FORMATE}
        mapped_categories = set(server.LEGACY_FORMAT_CATEGORIES[country])
        assert current_categories == mapped_categories | {"IBAN"}, (
            country,
            sorted(current_categories - mapped_categories - {"IBAN"}),
        )


def test_success_page_surfaces_only_english_customer_copy():
    assert '<html lang="en">' in server._SUCCESS_HTML
    assert "Payment successful" in server._SUCCESS_HTML
    assert "Zahlung" not in server._SUCCESS_HTML
    assert "Zurueck" not in server._SUCCESS_HTML


def test_orphaned_public_endpoints_are_gone():
    """Both routes were unauthenticated and unused by the landing page.

    /v1/request-key wrote name, email and free text in clear text; /v1/checkout
    let anyone create Stripe sessions. The landing page checks out through a
    Stripe payment link, so neither route has a caller.
    """
    for path in ("/v1/request-key", "/v1/checkout"):
        assert not any(getattr(route, "path", "") == path for route in server.app.routes)
        response = client.post(path, json={}, headers={"X-Forwarded-For": "198.51.100.43"})
        assert response.status_code == 404, (path, response.status_code)
    landing = client.get("/")
    assert landing.status_code == 200
    assert "/v1/checkout" not in landing.text
    assert "/v1/request-key" not in landing.text
    assert "buy.stripe.com" in landing.text


def test_key_sharing_limit():
    key = create_active_key("sub_locations")
    for index in range(server.MAX_IPS_PER_KEY):
        response = client.post(
            "/v2/classify",
            json={"text": "synthetic"},
            headers=ip_headers(f"198.51.101.{index + 1}", key),
        )
        assert response.status_code == 200
    blocked = client.post(
        "/v2/classify",
        json={"text": "synthetic"},
        headers=ip_headers("198.51.101.99", key),
    )
    assert blocked.status_code == 403
    assert "too many locations" in blocked.json()["detail"]


def test_cors_does_not_reflect_untrusted_origins():
    response = client.options(
        "/v2/classify",
        headers={
            "Origin": "https://attacker.example",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert response.headers.get("access-control-allow-origin") is None
    allowed = client.options(
        "/v2/classify",
        headers={
            "Origin": "https://allowed.example",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert allowed.headers["access-control-allow-origin"] == "https://allowed.example"


def test_signed_webhook_is_single_delivery_under_concurrency():
    sent_keys = []
    sent_lock = threading.Lock()

    def fake_send(email: str, key: str, daily_limit: int = server.DEFAULT_DAILY_LIMIT):
        with sent_lock:
            sent_keys.append((email, key))

    original_send = server._sende_key_email
    server._sende_key_email = fake_send
    try:
        event = {
            "id": "evt_parallel_http",
            "object": "event",
            "type": "checkout.session.completed",
            "data": {
                "object": {
                    "customer_email": "synthetic@example.invalid",
                    "customer": "cus_parallel",
                    "subscription": "sub_parallel_http",
                }
            },
        }
        payload = json.dumps(event, separators=(",", ":")).encode()
        headers = {
            "Stripe-Signature": stripe_signature(payload),
            "Content-Type": "application/json",
            "X-Forwarded-For": "198.51.100.60",
        }
        responses = []

        def deliver():
            try:
                response = client.post(
                    "/v1/stripe-webhook",
                    content=payload,
                    headers=headers,
                    raise_app_exceptions=True,
                )
                responses.append((response.status_code, response.text))
            except Exception as exc:
                responses.append((500, f"{type(exc).__name__}: {exc}"))

        threads = [threading.Thread(target=deliver) for _ in range(8)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        assert sorted(status for status, _ in responses) == [200] * 8, responses
        assert len(sent_keys) == 1
        delivered_key = sent_keys[0][1]
        row = server.db_conn.execute(
            "SELECT key, key_hash FROM api_keys WHERE stripe_subscription_id = ?",
            ("sub_parallel_http",),
        ).fetchone()
        assert delivered_key not in row["key"]
        assert row["key"].startswith("sha256:")
        assert row["key_hash"] == hashlib.sha256(delivered_key.encode()).hexdigest()
    finally:
        server._sende_key_email = original_send


def test_failed_webhook_remains_retryable():
    event = {
        "id": "evt_missing_fields",
        "object": "event",
        "type": "checkout.session.completed",
        "data": {"object": {}},
    }
    payload = json.dumps(event, separators=(",", ":")).encode()
    response = client.post(
        "/v1/stripe-webhook",
        content=payload,
        headers={
            "Stripe-Signature": stripe_signature(payload),
            "Content-Type": "application/json",
            "X-Forwarded-For": "198.51.100.70",
        },
    )
    assert response.status_code == 500
    row = server.db_conn.execute(
        "SELECT status FROM webhook_events WHERE event_id = 'evt_missing_fields'"
    ).fetchone()
    assert row["status"] == "failed"


def test_failed_delivery_leaves_no_plaintext_key():
    original_send = server._sende_key_email
    server._sende_key_email = lambda _email, _key, _limit=0: (_ for _ in ()).throw(
        RuntimeError("synthetic delivery failure")
    )
    try:
        event = {
            "id": "evt_delivery_failure",
            "object": "event",
            "type": "checkout.session.completed",
            "data": {"object": {
                "customer_email": "synthetic@example.invalid",
                "customer": "cus_delivery_failure",
                "subscription": "sub_delivery_failure",
            }},
        }
        payload = json.dumps(event, separators=(",", ":")).encode()
        response = client.post(
            "/v1/stripe-webhook",
            content=payload,
            headers={
                "Stripe-Signature": stripe_signature(payload),
                "Content-Type": "application/json",
            },
        )
        assert response.status_code == 500
        assert server.db_conn.execute(
            "SELECT 1 FROM api_keys WHERE stripe_subscription_id = ?",
            ("sub_delivery_failure",),
        ).fetchone() is None
    finally:
        server._sende_key_email = original_send


def test_deleted_subscription_event_wins_out_of_order():
    delivered = []
    original_send = server._sende_key_email
    server._sende_key_email = lambda email, key, limit=0: delivered.append((email, key))
    try:
        for event in (
            {
                "id": "evt_deleted_first",
                "object": "event",
                "type": "customer.subscription.deleted",
                "data": {"object": {"id": "sub_out_of_order"}},
            },
            {
                "id": "evt_checkout_late",
                "object": "event",
                "type": "checkout.session.completed",
                "data": {"object": {
                    "customer_email": "synthetic@example.invalid",
                    "customer": "cus_out_of_order",
                    "subscription": "sub_out_of_order",
                }},
            },
        ):
            payload = json.dumps(event, separators=(",", ":")).encode()
            response = client.post(
                "/v1/stripe-webhook",
                content=payload,
                headers={"Stripe-Signature": stripe_signature(payload)},
            )
            assert response.status_code == 200, response.text
        assert delivered == []
        assert server.db_conn.execute(
            "SELECT 1 FROM api_keys WHERE stripe_subscription_id = ?",
            ("sub_out_of_order",),
        ).fetchone() is None
    finally:
        server._sende_key_email = original_send


def test_logs_contain_no_raw_key_or_input_text():
    key = create_active_key("sub_log_privacy")
    marker = "SYNTHETIC_INPUT_MUST_NOT_APPEAR"
    response = client.post(
        "/v2/classify",
        json={"text": marker, "countries": ["de"]},
        headers=ip_headers("198.51.100.80", key),
    )
    assert response.status_code == 200
    combined = ""
    for path in [Path(server.AUDIT_LOG), Path(server.SECURITY_LOG)]:
        if path.exists():
            assert path.stat().st_mode & 0o777 == 0o600
            combined += path.read_text(encoding="utf-8")
    assert key not in combined
    assert marker not in combined


def test_classification_is_refused_while_the_audit_trail_cannot_be_written():
    key = create_active_key("sub_audit_fail_closed")
    blocker = Path(TEST_ROOT) / "logs" / "blocked-audit"
    blocker.write_text("a file where a directory would have to be", encoding="utf-8")
    original_audit = server.AUDIT_LOG
    server.AUDIT_LOG = str(blocker / "audit.log")
    try:
        before = client.get(
            "/v2/stats", headers=ip_headers("198.51.100.90", key)
        ).json()["today"]
        refused = client.post(
            "/v2/classify",
            json={"text": "IBAN DE89370400440532013000", "countries": ["de"]},
            headers=ip_headers("198.51.100.90", key),
        )
        assert refused.status_code == 503, refused.text
        assert "Audit trail" in refused.json()["detail"]

        # A refused classification must not consume part of the daily quota.
        after = client.get(
            "/v2/stats", headers=ip_headers("198.51.100.90", key)
        ).json()["today"]
        assert after == before, (before, after)

        # The directory itself stays writable, so only the recorded failure can
        # tell an operator that classifications are no longer being recorded.
        degraded = client.get("/v2/health")
        assert degraded.status_code == 503
        assert degraded.json()["status"] == "degraded"
        assert server.AUDIT_LOG in degraded.json()["log_write_failures"]

        blocker.unlink()
        recovered = client.post(
            "/v2/classify",
            json={"text": "IBAN DE89370400440532013000", "countries": ["de"]},
            headers=ip_headers("198.51.100.90", key),
        )
        assert recovered.status_code == 200, recovered.text
        assert server.AUDIT_LOG not in server.LOG_WRITE_FAILURES
        assert client.get("/v2/health").status_code == 200
    finally:
        server.AUDIT_LOG = original_audit
        server.LOG_WRITE_FAILURES.clear()


def test_security_log_failure_does_not_soften_a_rejection():
    blocker = Path(TEST_ROOT) / "logs" / "blocked-security"
    blocker.write_text("a file where a directory would have to be", encoding="utf-8")
    original_security = server.SECURITY_LOG
    server.SECURITY_LOG = str(blocker / "security.log")
    try:
        unauthenticated = client.post(
            "/v2/classify",
            json={"text": "irrelevant", "countries": ["de"]},
            headers=ip_headers("198.51.100.91"),
        )
        assert unauthenticated.status_code == 401, unauthenticated.text
        rejected = client.post(
            "/v2/classify",
            json={"text": "irrelevant", "countries": ["de"]},
            headers=ip_headers("198.51.100.91", "dsgvo_sk_live_not_a_real_key"),
        )
        assert rejected.status_code == 403, rejected.text
        assert server.SECURITY_LOG in server.LOG_WRITE_FAILURES
    finally:
        server.SECURITY_LOG = original_security
        blocker.unlink()
        server.LOG_WRITE_FAILURES.clear()


def test_tier_limits_are_read_from_configuration():
    assert server._parse_tier_limits("") == {}
    assert server._parse_tier_limits(" price_starter:1000 , price_business:10000 ") == {
        "price_starter": 1000,
        "price_business": 10000,
    }
    for malformed in ("price_starter", "price_starter:", ":1000", "price_starter:many"):
        try:
            server._parse_tier_limits(malformed)
        except RuntimeError:
            continue
        raise AssertionError(f"malformed tier entry accepted: {malformed!r}")

    business = {"id": "cs_tier", "line_items": {"data": [{"price": {"id": "price_business"}}]}}
    unknown = {"id": "cs_tier", "line_items": {"data": [{"price": {"id": "price_unlisted"}}]}}
    def limit_for(session: dict) -> int:
        return asyncio.run(server._daily_limit_for_session(session))

    original_limits = server.TIER_LIMITS
    try:
        # Without configured tiers no Stripe lookup happens at all.
        server.TIER_LIMITS = {}
        assert limit_for(business) == server.DEFAULT_DAILY_LIMIT
        server.TIER_LIMITS = {"price_business": 10000}
        assert limit_for(business) == 10000
        assert limit_for(unknown) == server.DEFAULT_DAILY_LIMIT
        # A session without line items must not reach Stripe in the loop.
        assert limit_for({"id": "cs_no_items", "line_items": {"data": []}}) == (
            server.DEFAULT_DAILY_LIMIT
        )
    finally:
        server.TIER_LIMITS = original_limits


def test_checkout_grants_the_limit_configured_for_its_price():
    delivered = []
    original_limits = server.TIER_LIMITS
    original_send = server._sende_key_email
    server.TIER_LIMITS = {"price_business": 10000}
    server._sende_key_email = lambda email, key, limit=0: delivered.append(limit)
    try:
        event = {
            "id": "evt_business_tier",
            "object": "event",
            "type": "checkout.session.completed",
            "data": {"object": {
                "id": "cs_business_tier",
                "customer_email": "synthetic@example.invalid",
                "customer": "cus_business_tier",
                "subscription": "sub_business_tier",
                "line_items": {"data": [{"price": {"id": "price_business"}}]},
            }},
        }
        payload = json.dumps(event, separators=(",", ":")).encode()
        response = client.post(
            "/v1/stripe-webhook",
            content=payload,
            headers={
                "Stripe-Signature": stripe_signature(payload),
                "Content-Type": "application/json",
            },
        )
        assert response.status_code == 200, response.text
        assert delivered == [10000]
        row = server.db_conn.execute(
            "SELECT limit_tag FROM api_keys WHERE stripe_subscription_id = ?",
            ("sub_business_tier",),
        ).fetchone()
        assert row["limit_tag"] == 10000
    finally:
        server.TIER_LIMITS = original_limits
        server._sende_key_email = original_send


if __name__ == "__main__":
    try:
        test_health_and_request_size()
        test_homepage_assets_are_served_without_path_traversal()
        test_proxy_chain_uses_nearest_untrusted_hop()
        test_auth_ban_is_persistent()
        test_quota_persists_and_stats_does_not_consume_calls()
        test_v1_contract_remains_compatible_during_v2_migration()
        test_v1_legacy_category_map_covers_every_renamed_country_format()
        test_success_page_surfaces_only_english_customer_copy()
        test_orphaned_public_endpoints_are_gone()
        test_key_sharing_limit()
        test_cors_does_not_reflect_untrusted_origins()
        test_signed_webhook_is_single_delivery_under_concurrency()
        test_failed_webhook_remains_retryable()
        test_failed_delivery_leaves_no_plaintext_key()
        test_deleted_subscription_event_wins_out_of_order()
        test_logs_contain_no_raw_key_or_input_text()
        test_classification_is_refused_while_the_audit_trail_cannot_be_written()
        test_security_log_failure_does_not_soften_a_rejection()
        test_tier_limits_are_read_from_configuration()
        test_checkout_grants_the_limit_configured_for_its_price()
        print("All server security tests passed.")
    finally:
        server.db_conn.close()
        shutil.rmtree(TEST_ROOT)
