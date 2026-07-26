#!/usr/bin/env python3
"""
DSGVO Shield API - PII-Klassifikation als Service.

Der Kunde schickt Text und optional Laendercodes, bekommt eine Stufe
zurueck. Die Erkennungslogik bleibt auf diesem Server.

Aufruf:
    uvicorn server:app --host 0.0.0.0 --port 8042
"""
import hashlib
import json
import os
import smtplib
import sys
import time
from datetime import datetime, timezone
from email.mime.text import MIMEText

import stripe
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel, Field
from pathlib import Path

sys.path.insert(0, os.path.dirname(__file__))
from db import init_db, get_key, create_key, deactivate_key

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

app = FastAPI(
    title="DSGVO Shield",
    description="Dreistufige PII-Klassifikation fuer europaeische Texte",
    version="0.3.0",
    docs_url=None,
    redoc_url=None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["POST"],
    allow_headers=["Authorization", "Content-Type"],
)

DB_PATH = os.environ.get("SHIELD_DB_PATH", "/data/shield.db")
db_conn = init_db(DB_PATH)

stripe.api_key = os.environ.get("STRIPE_SECRET_KEY", "")
STRIPE_WEBHOOK_SECRET = os.environ.get("STRIPE_WEBHOOK_SECRET", "")
STRIPE_PRICE_ID = os.environ.get("STRIPE_PRICE_ID", "")
SMTP_HOST = os.environ.get("SMTP_HOST", "")
SMTP_PORT = int(os.environ.get("SMTP_PORT", "587"))
SMTP_USER = os.environ.get("SMTP_USER", "")
SMTP_PASS = os.environ.get("SMTP_PASS", "")
SMTP_FROM = os.environ.get("SMTP_FROM", "frederik@frederikvonderheyden.de")

AUDIT_LOG = "/var/log/dsgvo-shield-audit.log"
nutzung = {}


class KlassifikationsAnfrage(BaseModel):
    text: str = Field(..., max_length=50000)
    laender: list[str] = Field(default=["de"])
    kontext: str = Field(default="", max_length=200)


class KlassifikationsAntwort(BaseModel):
    stufe: str
    kategorien: list[str]
    anzahl_kategorien: int
    laender: list[str]
    request_id: str
    ms: float


def _pruefe_key(auth: str | None) -> dict:
    if not auth or not auth.startswith("Bearer "):
        raise HTTPException(401, "Kein API-Key. Header: Authorization: Bearer <key>")
    key_str = auth.removeprefix("Bearer ").strip()
    kunde = get_key(db_conn, key_str)
    if not kunde:
        raise HTTPException(403, "Ungültiger oder deaktivierter API-Key")
    heute = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    zaehler_key = f"{key_str}:{heute}"
    nutzung[zaehler_key] = nutzung.get(zaehler_key, 0) + 1
    if nutzung[zaehler_key] > kunde["limit"]:
        raise HTTPException(429, f"Tageslimit erreicht ({kunde['limit']} Klassifikationen)")
    return kunde


def _audit(request_id: str, kunde: str, stufe: str, kategorien: list, ms: float, text_laenge: int, laender: list):
    eintrag = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "id": request_id,
        "kunde": kunde,
        "stufe": stufe,
        "kategorien": kategorien,
        "laender": laender,
        "text_bytes": text_laenge,
        "ms": round(ms, 1),
    }
    try:
        with open(AUDIT_LOG, "a") as f:
            f.write(json.dumps(eintrag, ensure_ascii=False) + "\n")
    except OSError:
        pass


@app.post("/v1/classify", response_model=KlassifikationsAntwort)
async def klassifiziere(
    anfrage: KlassifikationsAnfrage,
    authorization: str | None = Header(default=None),
):
    kunde = _pruefe_key(authorization)
    request_id = hashlib.sha256(
        f"{time.time_ns()}{anfrage.text[:50]}".encode()
    ).hexdigest()[:12]

    module = []
    for code in anfrage.laender:
        modul = LAENDER_MODULE.get(code.lower())
        if modul:
            module.append(modul)
    if not module:
        raise HTTPException(400, f"Unbekannte Laendercodes: {anfrage.laender}. Verfuegbar: {list(LAENDER_MODULE.keys())}")

    start = time.perf_counter()
    ergebnis = pruefe(anfrage.text, module)
    ms = (time.perf_counter() - start) * 1000

    alle_kategorien = ergebnis["sicher"] + ergebnis["pruefen"]

    _audit(request_id, kunde["kunde"], ergebnis["stufe"], alle_kategorien, ms, len(anfrage.text), anfrage.laender)

    return KlassifikationsAntwort(
        stufe=ergebnis["stufe"],
        kategorien=alle_kategorien,
        anzahl_kategorien=len(alle_kategorien),
        laender=anfrage.laender,
        request_id=request_id,
        ms=round(ms, 1),
    )


@app.get("/v1/health")
async def health():
    try:
        test = pruefe("Herr Mustermann, IBAN DE89370400440532013000", [de])
        ok = test["stufe"] == "SICHER"
    except Exception:
        ok = False
    return {
        "status": "ok" if ok else "degraded",
        "version": "0.3.0",
        "engine": "modular",
        "laender": list(LAENDER_MODULE.keys()),
    }


@app.get("/v1/stats")
async def stats(authorization: str | None = Header(default=None)):
    kunde = _pruefe_key(authorization)
    heute = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    zaehler_key = f"{kunde['key']}:{heute}"
    return {
        "kunde": kunde["kunde"],
        "heute": nutzung.get(zaehler_key, 0),
        "limit": kunde["limit"],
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


class KeyAnfrage(BaseModel):
    name: str = Field(..., max_length=200)
    email: str = Field(..., max_length=200)
    usecase: str = Field(default="", max_length=100)
    details: str = Field(default="", max_length=1000)


@app.post("/v1/request-key")
async def request_key(anfrage: KeyAnfrage):
    eintrag = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "name": anfrage.name,
        "email": anfrage.email,
        "usecase": anfrage.usecase,
        "details": anfrage.details,
    }
    try:
        with open("/var/log/dsgvo-shield-key-requests.log", "a") as f:
            f.write(json.dumps(eintrag, ensure_ascii=False) + "\n")
    except OSError:
        pass
    return {"status": "received"}


@app.post("/v1/checkout")
async def checkout():
    if not stripe.api_key or not STRIPE_PRICE_ID:
        raise HTTPException(503, "Stripe nicht konfiguriert")
    session = stripe.checkout.Session.create(
        mode="subscription",
        line_items=[{"price": STRIPE_PRICE_ID, "quantity": 1}],
        success_url="https://shield.promptandbuild.de/v1/success",
        cancel_url="https://shield.promptandbuild.de",
    )
    return {"url": session.url}


def _sende_key_email(email: str, api_key: str):
    body = f"""Hallo,

dein API-Key fuer DSGVO Shield ist bereit:

  {api_key}

Quickstart:

  curl -X POST https://shield.promptandbuild.de/v1/classify \\
    -H "Authorization: Bearer {api_key}" \\
    -H "Content-Type: application/json" \\
    -d '{{"text": "Herr Mueller, IBAN DE89370400440532013000", "laender": ["de"]}}'

Dein Tarif: Starter (29 EUR/Monat, 1.000 Calls/Tag, alle 10 Laender)

Dokumentation: https://shield.promptandbuild.de
Datenschutz: https://shield.promptandbuild.de/datenschutz

Bei Fragen: frederik@frederikvonderheyden.de
"""
    msg = MIMEText(body, "plain", "utf-8")
    msg["Subject"] = "Dein DSGVO Shield API-Key"
    msg["From"] = SMTP_FROM
    msg["To"] = email
    try:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=10) as srv:
            srv.starttls()
            srv.login(SMTP_USER, SMTP_PASS)
            srv.send_message(msg)
    except Exception as e:
        try:
            with open("/var/log/dsgvo-shield-audit.log", "a") as f:
                f.write(json.dumps({"ts": datetime.now(timezone.utc).isoformat(), "error": "smtp_failed", "email": email, "detail": str(e)}, ensure_ascii=False) + "\n")
        except OSError:
            pass


@app.post("/v1/stripe-webhook")
async def stripe_webhook(request: Request):
    payload = await request.body()
    sig = request.headers.get("stripe-signature", "")
    try:
        event = stripe.Webhook.construct_event(payload, sig, STRIPE_WEBHOOK_SECRET)
    except (ValueError, stripe.error.SignatureVerificationError):
        raise HTTPException(400, "Ungueltige Webhook-Signatur")

    if event["type"] == "checkout.session.completed":
        session = event["data"]["object"]
        email = session.get("customer_email") or session.get("customer_details", {}).get("email", "")
        customer_id = session.get("customer", "")
        subscription_id = session.get("subscription", "")
        if email and subscription_id:
            api_key = create_key(db_conn, email, customer_id, subscription_id, limit_tag=1000)
            _sende_key_email(email, api_key)

    elif event["type"] == "customer.subscription.deleted":
        subscription = event["data"]["object"]
        subscription_id = subscription.get("id", "")
        if subscription_id:
            deactivate_key(db_conn, subscription_id)

    return {"received": True}


_SUCCESS_HTML = """<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>DSGVO Shield - Zahlung erfolgreich</title>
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
<h1>Zahlung erfolgreich</h1>
<p>Dein API-Key wird in wenigen Sekunden per E-Mail zugestellt.</p>
<p>Pruefe auch deinen Spam-Ordner.</p>
<p><a href="/">Zurueck zur Startseite</a></p>
</div>
</body>
</html>"""


@app.get("/v1/success", response_class=HTMLResponse)
async def success():
    return _SUCCESS_HTML
