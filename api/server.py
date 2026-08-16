#!/usr/bin/env python3
"""Compliance Shield API — PII classification as a service."""
import asyncio
import hashlib
import hmac
import json
import os
import smtplib
import sys
import threading
import time
import uuid
from types import SimpleNamespace
from datetime import datetime, timezone
from email.mime.text import MIMEText

import stripe
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from pathlib import Path
from starlette.types import ASGIApp, Message, Receive, Scope, Send

sys.path.insert(0, os.path.dirname(__file__))
from db import (init_db, get_key, create_key, deactivate_key, reactivate_key,
                claim_event, complete_event, complete_checkout_event, fail_event,
                fail_checkout_event,
                log_key_ip, consume_daily_usage, release_daily_usage, get_daily_usage,
                record_abuse_event, count_abuse_events, consume_abuse_event,
                set_subscription_state, get_subscription_state)

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "engine"))
from klassifikation import pruefe
from laender import de, fr, nl, es, it, pl, at, be, pt, se

LAENDER_MODULE = {
    "de": de,
    "fr": fr,
    "nl": nl,
    "es": es,
    "it": it,
    "pl": pl,
    "at": at,
    "be": be,
    "pt": pt,
    "se": se,
}

LEGACY_FORMAT_CATEGORIES = {
    "de": {
        "TAX_ID": "STEUER_ID", "TAX_NUMBER": "STEUERNUMMER",
        "SOCIAL_SECURITY_NUMBER": "SOZIALVERSICHERUNG",
        "HEALTH_INSURANCE_NUMBER": "VERSICHERTENNUMMER",
        "VEHICLE_REGISTRATION": "KFZ_KENNZEICHEN", "PHONE_DE": "TELEFON_DE",
        "PHONE_INTL": "TELEFON_INTL", "IDENTITY_CARD": "AUSWEISNUMMER",
        "CREDIT_CARD": "KREDITKARTE", "PASSPORT": "REISEPASS",
        "COMMERCIAL_REGISTER": "HANDELSREGISTER",
    },
    "fr": {
        "SOCIAL_SECURITY_NUMBER": "NIR",
        "HEALTH_INSURANCE_CARD": "CARTE_VITALE",
        "BUSINESS_ESTABLISHMENT_NUMBER": "SIRET",
        "BUSINESS_ENTITY_NUMBER": "SIREN", "POSTAL_CODE": "CODE_POSTAL",
        "PHONE_FR": "TELEFON_FR", "PHONE_INTL": "TELEFON_INTL",
        "CREDIT_CARD": "KREDITKARTE", "IDENTITY_CARD": "CNI",
        "PASSPORT": "PASSEPORT",
    },
    "nl": {
        "PERSONAL_ID_NUMBER": "BSN", "COMMERCIAL_REGISTER": "KVK",
        "POSTAL_CODE": "POSTCODE_NL", "PHONE_NL": "TELEFON_NL",
        "PHONE_INTL": "TELEFON_INTL", "CREDIT_CARD": "KREDITKARTE",
        "DRIVING_LICENSE": "RIJBEWIJS", "PASSPORT": "PASPOORT",
    },
    "es": {
        "PERSONAL_ID_NUMBER": "DNI", "FOREIGNER_ID_NUMBER": "NIE",
        "CORPORATE_TAX_ID": "CIF", "SOCIAL_SECURITY_NUMBER": "NSS",
        "POSTAL_CODE": "CODIGO_POSTAL", "PHONE_ES": "TELEFON_ES",
        "PHONE_INTL": "TELEFON_INTL", "CREDIT_CARD": "KREDITKARTE",
        "PASSPORT": "PASAPORTE",
    },
    "it": {
        "TAX_CODE": "CODICE_FISCALE", "VAT_NUMBER": "PARTITA_IVA",
        "POSTAL_CODE": "CAP", "PHONE_IT": "TELEFON_IT",
        "MOBILE_PHONE": "TELEFON_MOBILE", "PHONE_INTL": "TELEFON_INTL",
        "CREDIT_CARD": "KREDITKARTE", "PASSPORT": "PASSAPORTO",
        "IDENTITY_CARD": "CARTA_IDENTITA",
    },
    "pl": {
        "PERSONAL_ID_NUMBER": "PESEL", "TAX_ID": "NIP",
        "BUSINESS_REGISTER_NUMBER": "REGON", "POSTAL_CODE": "KOD_POCZTOWY",
        "PHONE_PL": "TELEFON_PL", "PHONE_INTL": "TELEFON_INTL",
        "CREDIT_CARD": "KREDITKARTE", "IDENTITY_CARD": "DOWOD",
        "PASSPORT": "PASZPORT",
    },
    "at": {
        "SOCIAL_SECURITY_NUMBER": "SVNR", "VAT_ID": "UID",
        "TAX_NUMBER": "STEUERNUMMER", "POSTAL_CODE": "PLZ_AT",
        "PHONE_AT": "TELEFON_AT", "PHONE_INTL": "TELEFON_INTL",
        "CREDIT_CARD": "KREDITKARTE", "PASSPORT": "REISEPASS",
    },
    "be": {
        "PERSONAL_ID_NUMBER": "RIJKSREGISTER",
        "ENTERPRISE_NUMBER": "ONDERNEMINGSNUMMER", "POSTAL_CODE": "POSTCODE_BE",
        "PHONE_BE": "TELEFON_BE", "PHONE_INTL": "TELEFON_INTL",
        "CREDIT_CARD": "KREDITKARTE", "IDENTITY_CARD": "IDENTITEITSKAART",
    },
    "pt": {
        "TAX_ID": "NIF", "CITIZEN_CARD": "CC",
        "SOCIAL_SECURITY_NUMBER": "NISS", "POSTAL_CODE": "CODIGO_POSTAL",
        "PHONE_PT": "TELEFON_PT", "PHONE_INTL": "TELEFON_INTL",
        "CREDIT_CARD": "KREDITKARTE", "PASSPORT": "PASSAPORTE",
    },
    "se": {
        "PERSONAL_ID_NUMBER": "PERSONNUMMER",
        "ORGANIZATION_NUMBER": "ORGANISATIONSNUMMER",
        "POSTAL_CODE": "POSTNUMMER", "PHONE_SE": "TELEFON_SE",
        "PHONE_INTL": "TELEFON_INTL", "CREDIT_CARD": "KREDITKARTE",
        "PASSPORT": "PASS",
    },
}

LEGACY_CONTEXT_CATEGORIES = {
    "CREDENTIALS": "ZUGANGSDATEN", "PERSON_SALUTATION": "PERSON_ANREDE",
    "PERSON_FIELD": "PERSON_FELD", "DATE_OF_BIRTH": "GEBURTSDATUM",
    "PERSON_IDENTIFIER": "PERSON_KENNUNG",
    "HEALTH_WITH_IDENTIFIER": "GESUNDHEIT_ZU_KENNUNG",
    "SUSPECTED_NAME": "NAME_VERMUTET",
    "SUSPECTED_ADDRESS": "ANSCHRIFT_VERMUTET",
}


class RequestSizeLimitMiddleware:
    """Limit requests independently of Content-Length and Transfer-Encoding."""

    def __init__(self, app: ASGIApp, max_body_size: int = 65536):
        self.app = app
        self.max_body_size = max_body_size

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        if scope.get("method") in {"GET", "HEAD", "OPTIONS"}:
            await self.app(scope, receive, send)
            return

        headers = dict(scope.get("headers", []))
        content_length = headers.get(b"content-length")
        if content_length:
            try:
                if int(content_length) > self.max_body_size:
                    await self._reject(send)
                    return
            except ValueError:
                response = JSONResponse({"detail": "Invalid Content-Length"}, status_code=400)
                await response(scope, receive, send)
                return

        messages: list[Message] = []
        total = 0
        more_body = True
        while more_body:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            if message["type"] != "http.request":
                continue
            total += len(message.get("body", b""))
            if total > self.max_body_size:
                await self._reject(send)
                return
            messages.append(message)
            more_body = message.get("more_body", False)

        index = 0

        async def replay() -> Message:
            nonlocal index
            if index < len(messages):
                message = messages[index]
                index += 1
                return message
            return {"type": "http.request", "body": b"", "more_body": False}

        await self.app(scope, replay, send)

    async def _reject(self, send: Send) -> None:
        response = JSONResponse({"detail": "Request body too large"}, status_code=413)
        await response({"type": "http"}, self._empty_receive, send)

    @staticmethod
    async def _empty_receive() -> Message:
        return {"type": "http.request", "body": b"", "more_body": False}


app = FastAPI(
    title="Compliance Shield",
    description="Three-tier PII classification for European text",
    version="0.5.0",
    docs_url=None,
    redoc_url=None,
)
app.add_middleware(RequestSizeLimitMiddleware, max_body_size=65536)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        origin.strip()
        for origin in os.environ.get(
            "SHIELD_ALLOWED_ORIGINS",
            "https://shield.promptandbuild.de",
        ).split(",")
        if origin.strip()
    ],
    allow_methods=["POST"],
    allow_headers=["Authorization", "Content-Type"],
)
app.mount(
    "/assets",
    StaticFiles(directory=Path(__file__).parent / "assets"),
    name="homepage-assets",
)

DB_PATH = os.environ.get("SHIELD_DB_PATH", "/data/shield.db")
SEED_TEST_KEYS = os.environ.get("SHIELD_SEED_TEST_KEYS", "false").lower() == "true"
if SEED_TEST_KEYS and os.environ.get("SHIELD_ENV", "production") != "test":
    raise RuntimeError("SHIELD_SEED_TEST_KEYS is forbidden outside SHIELD_ENV=test")


def _parse_tier_limits(raw: str) -> dict[str, int]:
    """Read the price-to-limit map, e.g. "price_starter:1000,price_business:10000"."""
    limits: dict[str, int] = {}
    for part in raw.split(","):
        entry = part.strip()
        if not entry:
            continue
        price_id, separator, value = entry.partition(":")
        if not separator or not price_id.strip() or not value.strip().isdigit():
            raise RuntimeError(f"SHIELD_TIER_LIMITS entry is malformed: {entry!r}")
        limits[price_id.strip()] = int(value.strip())
    return limits


stripe.api_key = os.environ.get("STRIPE_SECRET_KEY", "")
STRIPE_WEBHOOK_SECRET = os.environ.get("STRIPE_WEBHOOK_SECRET", "")
DEFAULT_DAILY_LIMIT = int(os.environ.get("SHIELD_DEFAULT_DAILY_LIMIT", "1000"))
TIER_LIMITS = _parse_tier_limits(os.environ.get("SHIELD_TIER_LIMITS", ""))
SMTP_HOST = os.environ.get("SMTP_HOST", "")
SMTP_PORT = int(os.environ.get("SMTP_PORT", "587"))
SMTP_USER = os.environ.get("SMTP_USER", "")
SMTP_PASS = os.environ.get("SMTP_PASS", "")
SMTP_FROM = os.environ.get("SMTP_FROM", "frederik@frederikvonderheyden.de")
if not STRIPE_WEBHOOK_SECRET:
    raise RuntimeError("STRIPE_WEBHOOK_SECRET must be configured before startup")

AUDIT_LOG = "/var/log/dsgvo-shield-audit.log"
SECURITY_LOG = "/var/log/dsgvo-shield-security.log"
SECURITY_HASH_KEY = os.environ.get("SHIELD_SECURITY_HASH_KEY", "")
TRUST_PROXY_HEADERS = os.environ.get("SHIELD_TRUST_PROXY_HEADERS", "false").lower() == "true"
TRUSTED_PROXY_IPS = {
    value.strip()
    for value in os.environ.get("SHIELD_TRUSTED_PROXY_IPS", "").split(",")
    if value.strip()
}
if not SECURITY_HASH_KEY:
    raise RuntimeError("SHIELD_SECURITY_HASH_KEY must be configured before startup")
db_conn = init_db(DB_PATH, seed_test_keys=SEED_TEST_KEYS)
MAX_IPS_PER_KEY = 5
MAX_FAILED_AUTH_PER_IP = 10
MAX_REQUESTS_PER_IP_PER_MINUTE = 60

LOG_WRITE_FAILURES: dict[str, str] = {}
# Log writes happen on worker threads, and the health check reads the result
# while they run, so every access to the map is guarded.
_LOG_FAILURE_LOCK = threading.Lock()


def _note_log_failure(subject: str, error: OSError) -> None:
    with _LOG_FAILURE_LOCK:
        LOG_WRITE_FAILURES[subject] = type(error).__name__
    print(
        f"log_write_failed subject={subject} error={type(error).__name__}",
        file=sys.stderr,
        flush=True,
    )


def _clear_log_failure(subject: str) -> None:
    with _LOG_FAILURE_LOCK:
        LOG_WRITE_FAILURES.pop(subject, None)


def _log_failure_subjects() -> list[str]:
    with _LOG_FAILURE_LOCK:
        return sorted(LOG_WRITE_FAILURES)


def _append_json_log(path: str, entry: dict, retention_days: int) -> None:
    """Write metadata with daily rotation and bounded retention.

    Raises OSError when the entry could not be persisted. Callers that guard a
    compliance-relevant trail must let it propagate instead of continuing
    without a record.
    """
    entry = {"schema_version": 2, **entry}
    log_path = Path(path)
    now = datetime.now(timezone.utc)
    try:
        if log_path.exists():
            modified = datetime.fromtimestamp(log_path.stat().st_mtime, timezone.utc)
            if modified.date() != now.date():
                rotated = log_path.with_name(f"{log_path.name}.{modified:%Y-%m-%d}")
                os.replace(log_path, rotated)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
        os.chmod(log_path, 0o600)
    except OSError as error:
        _note_log_failure(path, error)
        raise
    _clear_log_failure(path)

    try:
        cutoff = now.timestamp() - retention_days * 86400
        for candidate in log_path.parent.glob(f"{log_path.name}.*"):
            if candidate.is_file() and candidate.stat().st_mtime < cutoff:
                candidate.unlink()
    except OSError as error:
        # The entry itself is already persisted; only the retention sweep
        # failed. That is a health-check concern, not a reason to reject the
        # request the caller is currently serving.
        _note_log_failure(f"{path}#retention", error)
        return
    _clear_log_failure(f"{path}#retention")


def _fingerprint(value: str) -> str:
    """Create a non-reversible, installation-specific reference."""
    if not SECURITY_HASH_KEY:
        raise RuntimeError("SHIELD_SECURITY_HASH_KEY must be configured")
    return hmac.new(
        SECURITY_HASH_KEY.encode(),
        value.encode(),
        hashlib.sha256,
    ).hexdigest()[:24]


def _client_ip(request: Request) -> str:
    peer = request.client.host if request.client else "unknown"
    if TRUST_PROXY_HEADERS and peer in TRUSTED_PROXY_IPS:
        forwarded = request.headers.get("x-forwarded-for", "")
        if forwarded:
            chain = [value.strip() for value in forwarded.split(",") if value.strip()]
            for candidate in reversed(chain):
                if candidate not in TRUSTED_PROXY_IPS:
                    return candidate
    return peer


def _security_log(event: str, detail: dict):
    entry = {"ts": datetime.now(timezone.utc).isoformat(), "event": event, **detail}
    try:
        _append_json_log(SECURITY_LOG, entry, retention_days=30)
    except OSError:
        # Security events are best effort: raising here would replace the
        # rejection the caller is about to send with a 503 and would let an
        # attacker convert a full disk into a bypass. The failure is visible
        # through /v2/health.
        pass


def _check_ip_rate_limit(ip: str):
    ip_ref = _fingerprint(ip)
    now = int(time.time())
    count = consume_abuse_event(db_conn, "request", ip_ref, now, 60)
    if count > MAX_REQUESTS_PER_IP_PER_MINUTE:
        _security_log("ip_rate_limit", {"ip_ref": ip_ref, "count": count})
        raise HTTPException(429, "Too many requests. Try again in a minute.")


def _check_ip_banned(ip: str):
    ip_ref = _fingerprint(ip)
    now = int(time.time())
    count = count_abuse_events(db_conn, "failed_auth", ip_ref, now - 3600)
    if count >= MAX_FAILED_AUTH_PER_IP:
        _security_log("ip_banned", {"ip_ref": ip_ref, "failed_attempts": count})
        raise HTTPException(403, "Too many failed authentication attempts. Try again later.")


def _record_failed_auth(ip: str):
    ip_ref = _fingerprint(ip)
    now = int(time.time())
    record_abuse_event(db_conn, "failed_auth", ip_ref, now)
    count = count_abuse_events(db_conn, "failed_auth", ip_ref, now - 3600)
    _security_log("failed_auth", {"ip_ref": ip_ref, "total_1h": count})


class ClassificationRequest(BaseModel):
    text: str = Field(..., max_length=50000)
    countries: list[str] = Field(default_factory=lambda: ["de"])
    context: str = Field(default="", max_length=200)


class ClassificationResponse(BaseModel):
    level: str
    categories: list[str]
    category_count: int
    countries: list[str]
    request_id: str
    ms: float


class LegacyClassificationRequest(BaseModel):
    text: str = Field(..., max_length=50000)
    laender: list[str] = Field(default_factory=lambda: ["de"])
    kontext: str = Field(default="", max_length=200)


class LegacyClassificationResponse(BaseModel):
    stufe: str
    kategorien: list[str]
    anzahl_kategorien: int
    laender: list[str]
    request_id: str
    ms: float


def _pruefe_key(auth: str | None, ip: str = "unknown", consume: bool = True) -> dict:
    _check_ip_banned(ip)
    _check_ip_rate_limit(ip)
    if not auth or not auth.startswith("Bearer "):
        _record_failed_auth(ip)
        raise HTTPException(401, "Missing API key. Header: Authorization: Bearer <key>")
    key_str = auth.removeprefix("Bearer ").strip()
    if len(key_str) > 200:
        _record_failed_auth(ip)
        raise HTTPException(401, "Invalid API key format")
    kunde = get_key(db_conn, key_str)
    if not kunde:
        _record_failed_auth(ip)
        raise HTTPException(403, "Invalid or disabled API key")
    key_ref = kunde["key_ref"]
    unique_ips = log_key_ip(db_conn, key_ref, _fingerprint(ip))
    if unique_ips > MAX_IPS_PER_KEY:
        _security_log("key_sharing_blocked", {
            "key_ref": key_ref,
            "ip_ref": _fingerprint(ip),
            "unique_ips": unique_ips,
        })
        raise HTTPException(403,
            f"API key used from too many locations ({unique_ips} IPs today, max {MAX_IPS_PER_KEY}). "
            "Contact frederik@frederikvonderheyden.de if this is legitimate use.")
    if consume:
        calls, kunde["usage_tag"] = consume_daily_usage(db_conn, key_ref)
        if calls > kunde["limit"]:
            raise HTTPException(429, f"Daily limit reached ({kunde['limit']} classifications)")
    return kunde


def _audit(request_id: str, customer: str, level: str, categories: list, ms: float, text_length: int, countries: list):
    entry = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "id": request_id,
        "customer": customer,
        "level": level,
        "categories": categories,
        "countries": countries,
        "text_bytes": text_length,
        "ms": round(ms, 1),
    }
    try:
        _append_json_log(AUDIT_LOG, entry, retention_days=90)
    except OSError:
        # Fail closed: a classification that leaves no audit record is worth
        # less to the customer than an honest error, because the record is
        # what makes the result usable as evidence.
        raise HTTPException(503, "Audit trail unavailable. Classification refused.") from None


def _classify_text(text: str, countries: list[str], customer: dict) -> ClassificationResponse:
    request_id = uuid.uuid4().hex[:16]

    module = []
    for code in countries:
        modul = LAENDER_MODULE.get(code.lower())
        if modul:
            module.append(modul)
    if not module:
        raise HTTPException(
            400,
            f"Unknown country codes: {countries}. "
            f"Available: {list(LAENDER_MODULE.keys())}",
        )

    start = time.perf_counter()
    ergebnis = pruefe(text, module)
    ms = (time.perf_counter() - start) * 1000

    categories = ergebnis["detected"] + ergebnis["review"]

    try:
        _audit(
            request_id,
            customer["key_ref"],
            ergebnis["level"],
            categories,
            ms,
            len(text.encode("utf-8")),
            countries,
        )
    except HTTPException:
        # The call was counted before it could be answered. A refused
        # classification must not cost the customer part of the daily quota.
        release_daily_usage(db_conn, customer["key_ref"], customer["usage_tag"])
        raise

    return ClassificationResponse(
        level=ergebnis["level"],
        categories=categories,
        category_count=len(categories),
        countries=countries,
        request_id=request_id,
        ms=round(ms, 1),
    )


def _legacy_categories(text: str, countries: list[str]) -> list[str]:
    legacy_modules = []
    for country in countries:
        code = country.lower()
        module = LAENDER_MODULE.get(code)
        if module is None:
            continue
        aliases = LEGACY_FORMAT_CATEGORIES.get(code, {})
        attributes = {
            name: value
            for name, value in vars(module).items()
            if not name.startswith("__")
        }
        attributes["FORMATE"] = [
            (aliases.get(name, name), pattern, validator)
            for name, pattern, validator in module.FORMATE
        ]
        legacy_modules.append(SimpleNamespace(**attributes))

    result = pruefe(text, legacy_modules)
    categories = result["detected"] + result["review"]
    return sorted(LEGACY_CONTEXT_CATEGORIES.get(category, category) for category in categories)


@app.post("/v2/classify", response_model=ClassificationResponse)
async def classify(
    request_body: ClassificationRequest,
    request: Request,
    authorization: str | None = Header(default=None),
):
    customer = _pruefe_key(authorization, ip=_client_ip(request))
    return _classify_text(request_body.text, request_body.countries, customer)


@app.post("/v1/classify", response_model=LegacyClassificationResponse, deprecated=True)
async def classify_legacy(
    request_body: LegacyClassificationRequest,
    request: Request,
    authorization: str | None = Header(default=None),
):
    customer = _pruefe_key(authorization, ip=_client_ip(request))
    result = _classify_text(request_body.text, request_body.laender, customer)
    legacy_levels = {"DETECTED": "SICHER", "REVIEW": "PRUEFEN", "CLEAR": "FREI"}
    legacy_categories = _legacy_categories(request_body.text, request_body.laender)
    return LegacyClassificationResponse(
        stufe=legacy_levels[result.level],
        kategorien=legacy_categories,
        anzahl_kategorien=len(legacy_categories),
        laender=result.countries,
        request_id=result.request_id,
        ms=result.ms,
    )


def _health_result() -> tuple[bool, dict]:
    # A writable directory is not the same as a writable log: a full disk
    # passes os.access and still loses every entry. The recorded failures are
    # what an operator needs to see.
    log_failures = _log_failure_subjects()
    try:
        test = pruefe("Herr Mustermann, IBAN DE89370400440532013000", [de])
        db_conn.execute("SELECT 1").fetchone()
        log_dir = Path(AUDIT_LOG).parent
        ok = (
            test["level"] == "DETECTED"
            and bool(SECURITY_HASH_KEY)
            and log_dir.exists()
            and os.access(log_dir, os.W_OK)
            and not log_failures
        )
    except Exception:
        ok = False
    payload = {
        "status": "ok" if ok else "degraded",
        "version": "0.5.0",
        "engine": "modular",
        "countries": list(LAENDER_MODULE.keys()),
    }
    if log_failures:
        payload["log_write_failures"] = log_failures
    return ok, payload


@app.get("/v2/health")
async def health():
    ok, payload = _health_result()
    return JSONResponse(payload, status_code=200 if ok else 503)


@app.get("/v1/health", deprecated=True)
async def health_legacy():
    ok, payload = _health_result()
    payload["laender"] = payload.pop("countries")
    return JSONResponse(payload, status_code=200 if ok else 503)


@app.get("/v2/stats")
async def stats(request: Request, authorization: str | None = Header(default=None)):
    client_ip = _client_ip(request)
    kunde = _pruefe_key(authorization, ip=client_ip, consume=False)
    return {
        "today": get_daily_usage(db_conn, kunde["key_ref"]),
        "limit": kunde["limit"],
        "countries": list(LAENDER_MODULE.keys()),
    }


@app.get("/v1/stats", deprecated=True)
async def stats_legacy(request: Request, authorization: str | None = Header(default=None)):
    customer = _pruefe_key(authorization, ip=_client_ip(request), consume=False)
    return {
        "heute": get_daily_usage(db_conn, customer["key_ref"]),
        "limit": customer["limit"],
        "laender": list(LAENDER_MODULE.keys()),
    }


_LANDING_HTML = (Path(__file__).parent / "landing.html").read_text(encoding="utf-8")
_DATENSCHUTZ_HTML = (Path(__file__).parent / "datenschutz.html").read_text(encoding="utf-8")


@app.get("/", response_class=HTMLResponse)
async def landing():
    return _LANDING_HTML


@app.get("/datenschutz", response_class=HTMLResponse)
async def datenschutz():
    return _DATENSCHUTZ_HTML


def _sende_key_email(email: str, api_key: str, daily_limit: int = DEFAULT_DAILY_LIMIT):
    html = f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"></head>
<body style="margin:0;padding:0;background:#f4f4f5;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;">
<table width="100%" cellpadding="0" cellspacing="0" style="background:#f4f4f5;padding:40px 20px;">
<tr><td align="center">
<table width="600" cellpadding="0" cellspacing="0" style="background:#ffffff;border-radius:12px;overflow:hidden;box-shadow:0 2px 8px rgba(0,0,0,0.06);">

<!-- Header -->
<tr><td style="background:#0C1222;padding:32px 40px;">
  <span style="color:#16A34A;font-size:24px;font-weight:700;letter-spacing:1px;">COMPLIANCE SHIELD</span>
  <p style="color:#94A3B8;font-size:13px;margin:6px 0 0;letter-spacing:2px;">PII CLASSIFICATION API</p>
</td></tr>

<!-- Welcome -->
<tr><td style="padding:36px 40px 24px;">
  <h1 style="color:#18181b;font-size:22px;font-weight:700;margin:0 0 12px;">Your API key is ready</h1>
  <p style="color:#52525b;font-size:15px;line-height:1.6;margin:0;">
    Your subscription is active. Below is everything you need to start classifying text for personal data.
  </p>
</td></tr>

<!-- API Key Box -->
<tr><td style="padding:0 40px 28px;">
  <div style="background:#f0fdf4;border:1px solid #bbf7d0;border-radius:8px;padding:20px 24px;">
    <p style="color:#16A34A;font-size:11px;font-weight:600;letter-spacing:2px;margin:0 0 8px;">YOUR API KEY</p>
    <code style="font-size:15px;color:#166534;word-break:break-all;font-family:'SF Mono',Monaco,Consolas,monospace;">{api_key}</code>
  </div>
  <p style="color:#a1a1aa;font-size:12px;margin:8px 0 0;">Keep this key private. Do not share it or commit it to version control.</p>
</td></tr>

<!-- Quick Start -->
<tr><td style="padding:0 40px 28px;">
  <h2 style="color:#18181b;font-size:16px;font-weight:700;margin:0 0 12px;">Quick start</h2>
  <p style="color:#52525b;font-size:14px;line-height:1.6;margin:0 0 12px;">
    Send a POST request to classify any text. The API returns one of three tiers:
  </p>
  <table width="100%" cellpadding="0" cellspacing="0" style="margin-bottom:16px;">
    <tr>
      <td style="padding:6px 12px;background:#f0fdf4;border-radius:4px 0 0 4px;border:1px solid #bbf7d0;border-right:0;">
        <code style="color:#166534;font-size:13px;font-weight:700;">DETECTED</code></td>
      <td style="padding:6px 12px;background:#f0fdf4;border-radius:0 4px 4px 0;border:1px solid #bbf7d0;border-left:0;">
        <span style="color:#52525b;font-size:13px;">Strong deterministic signal; review the returned categories</span></td>
    </tr>
    <tr><td colspan="2" style="height:4px;"></td></tr>
    <tr>
      <td style="padding:6px 12px;background:#fefce8;border-radius:4px 0 0 4px;border:1px solid #fef08a;border-right:0;">
        <code style="color:#854d0e;font-size:13px;font-weight:700;">REVIEW</code></td>
      <td style="padding:6px 12px;background:#fefce8;border-radius:0 4px 4px 0;border:1px solid #fef08a;border-left:0;">
        <span style="color:#52525b;font-size:13px;">Possible personal data (pattern match, no checksum)</span></td>
    </tr>
    <tr><td colspan="2" style="height:4px;"></td></tr>
    <tr>
      <td style="padding:6px 12px;background:#f4f4f5;border-radius:4px 0 0 4px;border:1px solid #e4e4e7;border-right:0;">
        <code style="color:#52525b;font-size:13px;font-weight:700;">CLEAR</code></td>
      <td style="padding:6px 12px;background:#f4f4f5;border-radius:0 4px 4px 0;border:1px solid #e4e4e7;border-left:0;">
        <span style="color:#52525b;font-size:13px;">No configured identifier detected; not a legal clearance</span></td>
    </tr>
  </table>

  <!-- Code Example -->
  <div style="background:#1e1e2e;border-radius:8px;padding:20px;overflow-x:auto;">
    <pre style="margin:0;font-family:'SF Mono',Monaco,Consolas,monospace;font-size:13px;line-height:1.6;color:#cdd6f4;white-space:pre-wrap;word-break:break-all;"><span style="color:#a6adc8;">$</span> <span style="color:#89b4fa;">curl</span> -X POST https://shield.promptandbuild.de/v2/classify \
  -H <span style="color:#a6e3a1;">"Authorization: Bearer {api_key}"</span> \
  -H <span style="color:#a6e3a1;">"Content-Type: application/json"</span> \
  -d <span style="color:#f9e2af;">'{{"text": "IBAN DE89 3704 0044 0532 0130 00"}}'</span></pre>
  </div>
  <div style="background:#0C1222;border-radius:0 0 8px 8px;padding:16px 20px;margin-top:1px;">
    <pre style="margin:0;font-family:'SF Mono',Monaco,Consolas,monospace;font-size:13px;line-height:1.5;color:#cdd6f4;"><span style="color:#a6adc8;">Response:</span>
<span style="color:#f9e2af;">{{"level": "DETECTED", "categories": ["IBAN"], "ms": 0.3}}</span></pre>
  </div>
</td></tr>

<!-- What it detects -->
<tr><td style="padding:0 40px 28px;">
  <h2 style="color:#18181b;font-size:16px;font-weight:700;margin:0 0 12px;">What it detects</h2>
  <table width="100%" cellpadding="0" cellspacing="0">
    <tr>
      <td style="padding:8px 0;color:#52525b;font-size:14px;border-bottom:1px solid #f4f4f5;" width="50%">IBANs (Mod97 validated)</td>
      <td style="padding:8px 0;color:#52525b;font-size:14px;border-bottom:1px solid #f4f4f5;" width="50%">Credit cards (Luhn)</td>
    </tr>
    <tr>
      <td style="padding:8px 0;color:#52525b;font-size:14px;border-bottom:1px solid #f4f4f5;">Tax IDs (DE, AT, ES, ...)</td>
      <td style="padding:8px 0;color:#52525b;font-size:14px;border-bottom:1px solid #f4f4f5;">National IDs (DNI, BSN, PESEL, and others)</td>
    </tr>
    <tr>
      <td style="padding:8px 0;color:#52525b;font-size:14px;border-bottom:1px solid #f4f4f5;">Email addresses</td>
      <td style="padding:8px 0;color:#52525b;font-size:14px;border-bottom:1px solid #f4f4f5;">Phone numbers</td>
    </tr>
    <tr>
      <td style="padding:8px 0;color:#52525b;font-size:14px;">Names (with salutation context)</td>
      <td style="padding:8px 0;color:#52525b;font-size:14px;">Addresses, health data, secrets</td>
    </tr>
  </table>
</td></tr>

<!-- Countries -->
<tr><td style="padding:0 40px 28px;">
  <h2 style="color:#18181b;font-size:16px;font-weight:700;margin:0 0 12px;">Supported countries</h2>
  <p style="color:#52525b;font-size:14px;line-height:1.6;margin:0;">
    DE, FR, NL, ES, IT, PL, AT, BE, PT, SE. Pass the <code style="background:#f4f4f5;padding:2px 6px;border-radius:4px;font-size:13px;">countries</code> parameter to target specific countries. If omitted, the API scans Germany (<code>de</code>).
  </p>
</td></tr>

<!-- Your plan -->
<tr><td style="padding:0 40px 28px;">
  <div style="background:#f4f4f5;border-radius:8px;padding:20px 24px;">
    <h2 style="color:#18181b;font-size:16px;font-weight:700;margin:0 0 8px;">Your plan</h2>
    <table width="100%" cellpadding="0" cellspacing="0">
      <tr>
        <td style="color:#52525b;font-size:14px;padding:4px 0;">Plan</td>
        <td style="color:#18181b;font-size:14px;font-weight:600;padding:4px 0;text-align:right;">Compliance Shield</td>
      </tr>
      <tr>
        <td style="color:#52525b;font-size:14px;padding:4px 0;">Daily limit</td>
        <td style="color:#18181b;font-size:14px;font-weight:600;padding:4px 0;text-align:right;">{daily_limit:,} classifications</td>
      </tr>
      <tr>
        <td style="color:#52525b;font-size:14px;padding:4px 0;">Countries</td>
        <td style="color:#18181b;font-size:14px;font-weight:600;padding:4px 0;text-align:right;">All 10</td>
      </tr>
    </table>
    <p style="color:#71717a;font-size:12px;line-height:1.6;margin:12px 0 0;">
      Also applies: max {MAX_IPS_PER_KEY} client IPs per key per day,
      {MAX_REQUESTS_PER_IP_PER_MINUTE} requests per IP per minute,
      64 KB request body, 50,000 characters per text. Tell us before you run
      Shield behind an autoscaler or a CI runner pool.
    </p>
  </div>
</td></tr>

<!-- Useful links -->
<tr><td style="padding:0 40px 36px;">
  <h2 style="color:#18181b;font-size:16px;font-weight:700;margin:0 0 12px;">Useful links</h2>
  <p style="margin:0;line-height:2;">
    <a href="https://shield.promptandbuild.de" style="color:#16A34A;font-size:14px;text-decoration:none;">Documentation &amp; API reference</a><br>
    <a href="https://shield.promptandbuild.de/datenschutz" style="color:#16A34A;font-size:14px;text-decoration:none;">Privacy policy</a><br>
    <a href="https://shield.promptandbuild.de/v2/health" style="color:#16A34A;font-size:14px;text-decoration:none;">Health check endpoint</a>
  </p>
</td></tr>

<!-- Footer -->
<tr><td style="background:#f9fafb;padding:24px 40px;border-top:1px solid #f4f4f5;">
  <p style="color:#a1a1aa;font-size:13px;line-height:1.6;margin:0;">
    Questions? Reply to this email or write to
    <a href="mailto:frederik@frederikvonderheyden.de" style="color:#16A34A;text-decoration:none;">frederik@frederikvonderheyden.de</a>
  </p>
  <p style="color:#d4d4d8;font-size:12px;margin:12px 0 0;">
    Compliance Shield by Frederik von der Heyden. German API hosting. Input text is not retained.
  </p>
</td></tr>

</table>
</td></tr>
</table>
</body>
</html>"""

    plain = f"""Your Compliance Shield API key is ready.

API KEY: {api_key}

Quick start:

  curl -X POST https://shield.promptandbuild.de/v2/classify \\
    -H "Authorization: Bearer {api_key}" \\
    -H "Content-Type: application/json" \\
    -d '{{"text": "IBAN DE89 3704 0044 0532 0130 00"}}'

The API returns one of three levels:
  DETECTED - Strong deterministic signal; review returned categories
  REVIEW   - Possible personal data; human or policy review is required
  CLEAR    - No configured identifier detected; not a legal clearance

Your plan: {daily_limit:,} classifications/day, all 10 countries
Limits: max {MAX_IPS_PER_KEY} client IPs per key per day,
{MAX_REQUESTS_PER_IP_PER_MINUTE} requests per IP per minute, 64 KB request
body, 50,000 characters per text

Docs: https://shield.promptandbuild.de
Privacy: https://shield.promptandbuild.de/datenschutz
Questions: frederik@frederikvonderheyden.de
"""

    from email.mime.multipart import MIMEMultipart
    msg = MIMEMultipart("alternative")
    msg["Subject"] = "Your Compliance Shield API Key"
    msg["From"] = SMTP_FROM
    msg["To"] = email
    msg.attach(MIMEText(plain, "plain", "utf-8"))
    msg.attach(MIMEText(html, "html", "utf-8"))
    try:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=10) as srv:
            srv.starttls()
            srv.login(SMTP_USER, SMTP_PASS)
            srv.send_message(msg)
    except Exception as e:
        try:
            _append_json_log(AUDIT_LOG, {
                "ts": datetime.now(timezone.utc).isoformat(),
                "error": "smtp_failed",
                "recipient_ref": _fingerprint(email),
                "detail": type(e).__name__,
            }, retention_days=90)
        except OSError:
            # The delivery failure below is the more important signal and must
            # not be masked by a logging error.
            pass
        raise RuntimeError("API-key delivery failed") from e


async def _session_price_id(session: dict) -> str:
    line_items = (session.get("line_items") or {}).get("data") or []
    if not line_items:
        # Stripe only embeds line items when they were expanded, so the price
        # usually has to be fetched. That call goes to a worker thread: it is
        # a blocking network roundtrip and would otherwise stall every
        # concurrent classification on this worker.
        try:
            listed = await asyncio.to_thread(
                stripe.checkout.Session.list_line_items, session.get("id", ""), limit=1
            )
            line_items = listed["data"]
        except Exception as error:
            _security_log("tier_lookup_failed", {"detail": type(error).__name__})
            return ""
    if not line_items:
        return ""
    price = line_items[0].get("price") or {}
    return price.get("id", "")


async def _daily_limit_for_session(session: dict) -> int:
    """Resolve the plan limit for a paid checkout session.

    Without SHIELD_TIER_LIMITS no Stripe lookup happens and every subscription
    receives the default limit, which is exactly the behaviour before tiers
    existed. An unknown price also falls back to the default rather than
    withholding access from a customer who has already paid.
    """
    if not TIER_LIMITS:
        return DEFAULT_DAILY_LIMIT
    return TIER_LIMITS.get(await _session_price_id(session), DEFAULT_DAILY_LIMIT)


@app.post("/v1/stripe-webhook")
async def stripe_webhook(request: Request):
    payload = await request.body()
    sig = request.headers.get("stripe-signature", "")
    try:
        event = stripe.Webhook.construct_event(payload, sig, STRIPE_WEBHOOK_SECRET)
    except (ValueError, stripe.error.SignatureVerificationError):
        _security_log("webhook_invalid_signature", {"signature_present": bool(sig)})
        raise HTTPException(400, "Invalid webhook signature")
    if hasattr(event, "to_dict"):
        event = event.to_dict()

    event_id = event.get("id", "")
    event_type = event["type"]

    claim_token = claim_event(db_conn, event_id, event_type)
    if not claim_token:
        _security_log("webhook_duplicate", {
            "event_ref": _fingerprint(event_id),
            "type": event_type,
        })
        return {"received": True, "duplicate": True}

    api_key = None
    checkout_suppressed = False
    try:
        if event_type == "checkout.session.completed":
            session = event["data"]["object"]
            email = session.get("customer_email") or session.get("customer_details", {}).get("email", "")
            customer_id = session.get("customer", "")
            subscription_id = session.get("subscription", "")
            if not email or not subscription_id:
                raise ValueError("Checkout event lacks customer email or subscription")
            if get_subscription_state(db_conn, subscription_id) in ("deleted", "past_due", "unpaid"):
                checkout_suppressed = True
                _security_log("checkout_suppressed_inactive_subscription", {
                    "subscription_ref": _fingerprint(subscription_id),
                })
            else:
                daily_limit = await _daily_limit_for_session(session)
                set_subscription_state(db_conn, subscription_id, "active")
                api_key = create_key(
                    db_conn, email, customer_id, subscription_id, limit_tag=daily_limit
                )
                _sende_key_email(email, api_key, daily_limit)
                _security_log("key_created", {
                    "customer_ref": _fingerprint(email),
                    "subscription_ref": _fingerprint(subscription_id),
                    "daily_limit": daily_limit,
                })

        elif event_type == "customer.subscription.deleted":
            subscription = event["data"]["object"]
            subscription_id = subscription.get("id", "")
            if subscription_id:
                set_subscription_state(db_conn, subscription_id, "deleted")
                deactivated = deactivate_key(db_conn, subscription_id)
                _security_log("subscription_deleted", {
                    "subscription_ref": _fingerprint(subscription_id),
                    "key_deactivated": deactivated,
                })

        elif event_type == "customer.subscription.updated":
            subscription = event["data"]["object"]
            subscription_id = subscription.get("id", "")
            status = subscription.get("status", "")
            if subscription_id:
                set_subscription_state(db_conn, subscription_id, status)
                if status in ("past_due", "unpaid"):
                    deactivated = deactivate_key(db_conn, subscription_id)
                    _security_log("subscription_past_due", {
                        "subscription_ref": _fingerprint(subscription_id),
                        "status": status,
                        "key_deactivated": deactivated,
                    })
                elif status == "active":
                    reactivated = reactivate_key(db_conn, subscription_id)
                    if reactivated:
                        _security_log("subscription_reactivated", {
                            "subscription_ref": _fingerprint(subscription_id),
                        })

        elif event_type == "invoice.payment_failed":
            invoice = event["data"]["object"]
            subscription_id = invoice.get("subscription", "")
            attempt = invoice.get("attempt_count", 0)
            _security_log("payment_failed", {
                "subscription_ref": _fingerprint(subscription_id),
                "attempt": attempt,
            })

        if event_type == "checkout.session.completed" and not checkout_suppressed:
            complete_checkout_event(db_conn, event_id, api_key, claim_token)
        else:
            complete_event(db_conn, event_id, claim_token)
    except Exception:
        if event_type == "checkout.session.completed":
            fail_checkout_event(db_conn, event_id, api_key, claim_token)
        else:
            fail_event(db_conn, event_id, claim_token)
        raise
    return {"received": True}


_SUCCESS_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="icon" href="data:,">
<title>Compliance Shield — Payment successful</title>
<style>
body { font-family: system-ui, sans-serif; background: #0f172a; color: #e2e8f0; display: flex; align-items: center; justify-content: center; min-height: 100vh; margin: 0; }
.card { background: #1e293b; border-radius: 16px; padding: 3rem; max-width: 480px; text-align: center; }
h1 { color: #22c55e; font-size: 1.5rem; }
p { line-height: 1.6; }
a { color: #3b82f6; }
</style>
</head>
<body>
<div class="card">
<h1>Payment successful</h1>
<p>Your API key will arrive by email within a few seconds.</p>
<p>Please check your spam folder as well.</p>
<p><a href="/">Back to the home page</a></p>
</div>
</body>
</html>"""


@app.get("/v1/success", response_class=HTMLResponse)
async def success():
    return _SUCCESS_HTML
