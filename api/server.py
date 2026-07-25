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
import sys
import time
from datetime import datetime, timezone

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
