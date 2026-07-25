# Self-Service Monetarisierung Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Vollautomatische Stripe-basierte API-Key-Verkäufe für DSGVO Shield -- Checkout, Key-Generierung, E-Mail-Versand, Kündigung ohne manuellen Eingriff.

**Architecture:** Alles in der bestehenden FastAPI-App (`api/server.py`). SQLite als Key-Store ersetzt das hardcoded `API_KEYS` Dict. Stripe Hosted Checkout für Zahlung, Webhook für Event-Verarbeitung, SMTP für Key-Zustellung.

**Tech Stack:** Python 3.12, FastAPI, stripe>=11.0.0, SQLite3 (stdlib), smtplib (stdlib)

## Global Constraints

- Umlaute: IMMER ä/ö/ü/ß verwenden
- Key-Format: `dsgvo_sk_live_` + 32 Hex-Zeichen (`secrets.token_hex(16)`)
- Tier: Starter, 29 EUR/Monat, 1.000 Calls/Tag, alle 10 Länder
- Env-Variablen: `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET`, `STRIPE_PRICE_ID`, `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASS`, `SMTP_FROM`
- Docker Volume für SQLite DB unter `/data/shield.db`
- Bestehende Test-Keys als Seed migrieren
- `/v1/request-key` Route bleibt als Fallback

---

### Task 1: SQLite Key-Store + Key-Validierung umbauen

**Files:**
- Create: `api/db.py` (SQLite-Modul, ~60 Zeilen)
- Modify: `api/server.py:56-92` (API_KEYS Dict + _pruefe_key ersetzen)
- Create: `api/test_db.py` (Unit-Tests für DB-Modul)

**Interfaces:**
- Produces: `init_db(path) -> Connection`, `get_key(conn, key_str) -> dict|None`, `create_key(conn, email, stripe_cust, stripe_sub, limit) -> str`, `deactivate_key(conn, stripe_sub) -> bool`

- [ ] **Step 1: Write api/db.py with SQLite schema and key operations**

```python
import secrets
import sqlite3
from datetime import datetime, timezone

DB_PATH = "/data/shield.db"

def init_db(path: str = DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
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
    for key, info in [
        ("dsgvo_test_key_001", {"email": "test@internal", "limit": 10000}),
        ("dsgvo_demo_key_readonly", {"email": "demo@internal", "limit": 100}),
    ]:
        conn.execute(
            "INSERT OR IGNORE INTO api_keys (key, kunde_email, limit_tag) VALUES (?, ?, ?)",
            (key, info["email"], info["limit"]),
        )
    conn.commit()
    return conn

def get_key(conn: sqlite3.Connection, key_str: str) -> dict | None:
    row = conn.execute(
        "SELECT key, kunde_email, limit_tag, aktiv FROM api_keys WHERE key = ?",
        (key_str,),
    ).fetchone()
    if not row or not row["aktiv"]:
        return None
    return {"key": row["key"], "kunde": row["kunde_email"], "limit": row["limit_tag"]}

def create_key(conn: sqlite3.Connection, email: str, stripe_customer_id: str, stripe_subscription_id: str, limit_tag: int = 1000) -> str:
    key = f"dsgvo_sk_live_{secrets.token_hex(16)}"
    conn.execute(
        "INSERT INTO api_keys (key, kunde_email, stripe_customer_id, stripe_subscription_id, limit_tag) VALUES (?, ?, ?, ?, ?)",
        (key, email, stripe_customer_id, stripe_subscription_id, limit_tag),
    )
    conn.commit()
    return key

def deactivate_key(conn: sqlite3.Connection, stripe_subscription_id: str) -> bool:
    now = datetime.now(timezone.utc).isoformat()
    cur = conn.execute(
        "UPDATE api_keys SET aktiv = 0, deaktiviert_am = ? WHERE stripe_subscription_id = ? AND aktiv = 1",
        (now, stripe_subscription_id),
    )
    conn.commit()
    return cur.rowcount > 0
```

- [ ] **Step 2: Write api/test_db.py**

```python
import os
import tempfile
from db import init_db, get_key, create_key, deactivate_key

def test_init_seeds():
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        path = f.name
    try:
        conn = init_db(path)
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
        conn = init_db(path)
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
        conn = init_db(path)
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
        conn = init_db(path)
        assert get_key(conn, "nonexistent_key") is None
        conn.close()
    finally:
        os.unlink(path)

if __name__ == "__main__":
    test_init_seeds()
    test_create_and_get()
    test_deactivate()
    test_unknown_key()
    print("Alle DB-Tests bestanden.")
```

- [ ] **Step 3: Run DB tests**

Run: `cd /home/developer/dsgvo-shield/api && python3 test_db.py`
Expected: "Alle DB-Tests bestanden."

- [ ] **Step 4: Modify server.py -- replace hardcoded API_KEYS with SQLite**

In `api/server.py`, replace lines 56-92:

Remove the `API_KEYS` dict (lines 56-59). Add import and init at module level:

```python
from db import init_db, get_key

DB_PATH = os.environ.get("SHIELD_DB_PATH", "/data/shield.db")
db_conn = init_db(DB_PATH)
```

Replace `_pruefe_key()`:

```python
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
```

Remove the `stats` endpoint's API_KEYS reference (line 168) -- replace with:

```python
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
```

- [ ] **Step 5: Run existing engine tests to verify nothing broke**

Run: `cd /home/developer/dsgvo-shield/engine && python3 test_engine.py`
Expected: "400/400 bestanden"

- [ ] **Step 6: Commit**

```bash
git add api/db.py api/test_db.py api/server.py
git commit -m "feat: SQLite Key-Store ersetzt hardcoded API_KEYS"
```

---

### Task 2: Stripe Checkout + Webhook Endpoints

**Files:**
- Modify: `api/server.py` (neue Endpoints hinzufügen)
- Modify: `requirements.txt` (stripe hinzufügen)

**Interfaces:**
- Consumes: `create_key(conn, email, stripe_cust, stripe_sub, limit) -> str`, `deactivate_key(conn, stripe_sub) -> bool` aus `api/db.py`
- Produces: `POST /v1/checkout` (gibt `{"url": "https://checkout.stripe.com/..."}` zurück), `POST /v1/stripe-webhook` (verarbeitet Stripe Events), `GET /v1/success` (Danke-Seite HTML)

- [ ] **Step 1: Add stripe to requirements.txt**

```
fastapi==0.115.12
uvicorn==0.34.2
pydantic==2.11.3
stripe>=11.0.0
```

- [ ] **Step 2: Add Stripe checkout endpoint to server.py**

After the existing imports, add:

```python
import secrets
import smtplib
from email.mime.text import MIMEText
import stripe

stripe.api_key = os.environ.get("STRIPE_SECRET_KEY", "")
STRIPE_WEBHOOK_SECRET = os.environ.get("STRIPE_WEBHOOK_SECRET", "")
STRIPE_PRICE_ID = os.environ.get("STRIPE_PRICE_ID", "")
SMTP_HOST = os.environ.get("SMTP_HOST", "")
SMTP_PORT = int(os.environ.get("SMTP_PORT", "587"))
SMTP_USER = os.environ.get("SMTP_USER", "")
SMTP_PASS = os.environ.get("SMTP_PASS", "")
SMTP_FROM = os.environ.get("SMTP_FROM", "shield@frederikvonderheyden.de")
```

Add checkout endpoint:

```python
@app.post("/v1/checkout")
async def checkout():
    if not STRIPE_PRICE_ID:
        raise HTTPException(503, "Stripe nicht konfiguriert")
    session = stripe.checkout.Session.create(
        mode="subscription",
        line_items=[{"price": STRIPE_PRICE_ID, "quantity": 1}],
        success_url="https://shield.promptandbuild.de/v1/success",
        cancel_url="https://shield.promptandbuild.de/#key",
    )
    return {"url": session.url}
```

- [ ] **Step 3: Add E-Mail sending function**

```python
def _sende_key_email(email: str, api_key: str):
    body = f"""Hallo,

dein API-Key für DSGVO Shield ist bereit:

  {api_key}

Quickstart:

  curl -X POST https://shield.promptandbuild.de/v1/classify \\
    -H "Authorization: Bearer {api_key}" \\
    -H "Content-Type: application/json" \\
    -d '{{"text": "Herr Müller, IBAN DE89370400440532013000", "laender": ["de"]}}'

Dein Tarif: Starter (29 EUR/Monat, 1.000 Calls/Tag, alle 10 Länder)

Dokumentation: https://shield.promptandbuild.de
Datenschutz: https://shield.promptandbuild.de/datenschutz

Bei Fragen: frederik@frederikvonderheyden.de
"""
    msg = MIMEText(body, "plain", "utf-8")
    msg["Subject"] = "Dein DSGVO Shield API-Key"
    msg["From"] = SMTP_FROM
    msg["To"] = email
    try:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.starttls()
            server.login(SMTP_USER, SMTP_PASS)
            server.send_message(msg)
    except Exception as e:
        with open("/var/log/dsgvo-shield-mail-errors.log", "a") as f:
            f.write(f"{datetime.now(timezone.utc).isoformat()} FAIL {email}: {e}\n")
```

- [ ] **Step 4: Add Stripe webhook endpoint**

```python
@app.post("/v1/stripe-webhook")
async def stripe_webhook(request: Request):
    payload = await request.body()
    sig = request.headers.get("stripe-signature", "")
    try:
        event = stripe.Webhook.construct_event(payload, sig, STRIPE_WEBHOOK_SECRET)
    except (ValueError, stripe.error.SignatureVerificationError):
        raise HTTPException(400, "Ungültige Webhook-Signatur")

    if event["type"] == "checkout.session.completed":
        session = event["data"]["object"]
        email = session.get("customer_email") or session.get("customer_details", {}).get("email", "unbekannt")
        customer_id = session.get("customer", "")
        subscription_id = session.get("subscription", "")
        api_key = create_key(db_conn, email, customer_id, subscription_id, 1000)
        _sende_key_email(email, api_key)

    elif event["type"] == "customer.subscription.deleted":
        subscription = event["data"]["object"]
        subscription_id = subscription.get("id", "")
        deactivate_key(db_conn, subscription_id)

    return {"status": "ok"}
```

- [ ] **Step 5: Add success page endpoint**

```python
_SUCCESS_HTML = """<!DOCTYPE html>
<html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Danke — DSGVO Shield</title>
<style>
body{font-family:-apple-system,system-ui,sans-serif;background:#FAF8F5;color:#2D2A26;display:flex;align-items:center;justify-content:center;min-height:100vh;margin:0}
.card{max-width:480px;text-align:center;padding:3rem 2rem}
h1{font-size:1.6rem;margin-bottom:1rem}
p{color:#6B6560;line-height:1.6;margin-bottom:1rem}
a{color:#D64933;text-decoration:none}
</style></head><body>
<div class="card">
<h1>Zahlung erfolgreich</h1>
<p>Dein API-Key wird in wenigen Sekunden per E-Mail zugestellt.</p>
<p>Prüfe auch deinen Spam-Ordner falls die Mail nicht ankommt.</p>
<p><a href="/">Zurück zur Startseite</a></p>
</div></body></html>"""

@app.get("/v1/success", response_class=HTMLResponse)
async def success():
    return _SUCCESS_HTML
```

- [ ] **Step 6: Add db import for create_key and deactivate_key**

Ensure the import at top of server.py includes all needed functions:

```python
from db import init_db, get_key, create_key, deactivate_key
```

- [ ] **Step 7: Run engine tests to verify nothing broke**

Run: `cd /home/developer/dsgvo-shield/engine && python3 test_engine.py`
Expected: "400/400 bestanden"

- [ ] **Step 8: Commit**

```bash
git add api/server.py requirements.txt
git commit -m "feat: Stripe Checkout, Webhook und E-Mail-Versand"
```

---

### Task 3: Landing Page Pricing + Docker Deploy

**Files:**
- Modify: `api/landing.html:614-690` (Key-Sektion ersetzen durch Pricing)
- Modify: `docker-compose.yml` (Volume + Env-Variablen)

**Interfaces:**
- Consumes: `POST /v1/checkout` (gibt `{"url": "..."}` zurück)

- [ ] **Step 1: Replace the Key-Anfrage section in landing.html**

Replace lines 614-657 (`<section id="key">` bis `</section>` inkl. CTA-Section) with:

```html
<section id="key">
  <div class="wrap">
    <div class="sec-eyebrow">Pricing</div>
    <h2 class="sec-title">Ein Tarif. Alles drin.</h2>
    <p class="sec-desc">Keine versteckten Kosten. Jederzeit kündbar.</p>

    <div class="form-card" style="max-width:420px;margin:0 auto;text-align:center">
      <div style="font-family:var(--display);font-size:0.85rem;text-transform:uppercase;letter-spacing:0.08em;color:var(--accent);margin-bottom:0.8rem">Starter</div>
      <div style="font-size:2.8rem;font-weight:700;line-height:1">29€<span style="font-size:1rem;font-weight:400;color:var(--ink-dim)">/Monat</span></div>
      <ul style="list-style:none;padding:0;margin:1.5rem 0;text-align:left;font-size:0.92rem;color:var(--ink-dim)">
        <li style="padding:0.4rem 0;border-bottom:1px solid rgba(45,42,38,0.08)">✓ 1.000 API-Calls pro Tag</li>
        <li style="padding:0.4rem 0;border-bottom:1px solid rgba(45,42,38,0.08)">✓ Alle 10 EU-Länder</li>
        <li style="padding:0.4rem 0;border-bottom:1px solid rgba(45,42,38,0.08)">✓ Mathematische Validierung</li>
        <li style="padding:0.4rem 0;border-bottom:1px solid rgba(45,42,38,0.08)">✓ &lt;1ms Latenz</li>
        <li style="padding:0.4rem 0;border-bottom:1px solid rgba(45,42,38,0.08)">✓ EU-Hosting (Hetzner DE)</li>
        <li style="padding:0.4rem 0">✓ Jederzeit kündbar</li>
      </ul>
      <button onclick="startCheckout()" class="btn-accent" style="width:100%;padding:0.9rem;font-size:1rem;cursor:pointer" id="checkoutBtn">Jetzt starten</button>
      <p style="font-size:0.78rem;color:var(--ink-faint);margin-top:0.8rem">Sichere Zahlung über Stripe. Rechnung automatisch per E-Mail.</p>
    </div>

    <p style="text-align:center;margin-top:1.5rem;font-size:0.85rem;color:var(--ink-faint)">
      Nur evaluieren? <a href="#" onclick="document.getElementById('legacyForm').style.display='block';this.style.display='none';return false">Kostenlosen Test-Key anfragen</a>
    </p>
    <div id="legacyForm" style="display:none;max-width:420px;margin:1rem auto 0">
      <form id="keyForm" onsubmit="return submitForm(event)">
        <div><label for="name">Name / Unternehmen</label><input type="text" id="name" required placeholder="Ihr Name oder Unternehmen"></div>
        <div><label for="email">E-Mail</label><input type="email" id="email" required placeholder="ihre@email.de"></div>
        <div><label for="details">Kurze Beschreibung</label><textarea id="details" placeholder="Wofür möchten Sie DSGVO Shield einsetzen?"></textarea></div>
        <button type="submit" class="btn-accent">Test-Key anfragen</button>
      </form>
      <div class="response-box" id="responseBox"><p>Anfrage gesendet. Wir melden uns innerhalb von 24h.</p></div>
    </div>
  </div>
</section>
```

- [ ] **Step 2: Replace the JavaScript in landing.html**

Replace the `<script>` block (lines 664-687) with:

```html
<script>
function startCheckout(){
  var btn=document.getElementById('checkoutBtn');
  btn.textContent='Weiterleitung...';
  btn.disabled=true;
  fetch('/v1/checkout',{method:'POST'})
    .then(function(r){return r.json()})
    .then(function(d){if(d.url)window.location.href=d.url;else{btn.textContent='Fehler -- bitte erneut versuchen';btn.disabled=false}})
    .catch(function(){btn.textContent='Fehler -- bitte erneut versuchen';btn.disabled=false});
}
function submitForm(e){
  e.preventDefault();
  var f=document.getElementById('keyForm');
  var d={name:document.getElementById('name').value,email:document.getElementById('email').value,details:document.getElementById('details').value};
  fetch('/v1/request-key',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})
    .then(function(){document.getElementById('responseBox').classList.add('show');f.style.display='none'})
    .catch(function(){document.getElementById('responseBox').classList.add('show');f.style.display='none'});
  return false;
}
</script>
```

- [ ] **Step 3: Update docker-compose.yml with volume and env vars**

```yaml
services:
  dsgvo-shield:
    build:
      context: .
      dockerfile: Dockerfile
    container_name: dsgvo-shield
    restart: unless-stopped
    expose:
      - "8042"
    volumes:
      - shield-data:/data
    environment:
      - SHIELD_DB_PATH=/data/shield.db
      - STRIPE_SECRET_KEY=${STRIPE_SECRET_KEY}
      - STRIPE_WEBHOOK_SECRET=${STRIPE_WEBHOOK_SECRET}
      - STRIPE_PRICE_ID=${STRIPE_PRICE_ID}
      - SMTP_HOST=${SMTP_HOST}
      - SMTP_PORT=${SMTP_PORT:-587}
      - SMTP_USER=${SMTP_USER}
      - SMTP_PASS=${SMTP_PASS}
      - SMTP_FROM=${SMTP_FROM:-shield@frederikvonderheyden.de}
    labels:
      - "traefik.enable=true"
      - "traefik.http.routers.dsgvo-shield.rule=Host(`shield.promptandbuild.de`)"
      - "traefik.http.routers.dsgvo-shield.entrypoints=https"
      - "traefik.http.routers.dsgvo-shield.tls=true"
      - "traefik.http.routers.dsgvo-shield.tls.certresolver=letsencrypt"
      - "traefik.http.services.dsgvo-shield.loadbalancer.server.port=8042"
      - "traefik.docker.network=coolify"
    networks:
      - coolify

volumes:
  shield-data:

networks:
  coolify:
    external: true
```

- [ ] **Step 4: Run engine tests**

Run: `cd /home/developer/dsgvo-shield/engine && python3 test_engine.py`
Expected: "400/400 bestanden"

- [ ] **Step 5: Commit**

```bash
git add api/landing.html docker-compose.yml
git commit -m "feat: Pricing-Sektion und Docker-Volume für Self-Service"
```

---

### Task 4: Stripe Account Setup + Deploy + E2E-Verifikation

**Files:**
- Create: `.env` auf Forma-Server (nicht im Repo)

- [ ] **Step 1: Stripe Account einrichten (manuell durch Frederik)**

Frederik muss:
1. Neuen Stripe-Account anlegen unter https://dashboard.stripe.com
2. Produkt "DSGVO Shield Starter" anlegen, Preis 29 EUR/Monat (recurring)
3. Die Price-ID notieren (`price_...`)
4. API-Keys aus Dashboard holen (Secret Key `sk_live_...`)
5. Webhook-Endpoint einrichten: `https://shield.promptandbuild.de/v1/stripe-webhook`
   - Events: `checkout.session.completed`, `customer.subscription.deleted`
6. Webhook-Secret notieren (`whsec_...`)

- [ ] **Step 2: .env auf Forma-Server anlegen**

```bash
ssh root@178.105.140.102
cat > /home/developer/dsgvo-shield-new/.env << 'EOF'
STRIPE_SECRET_KEY=sk_live_HIER_EINFUEGEN
STRIPE_WEBHOOK_SECRET=whsec_HIER_EINFUEGEN
STRIPE_PRICE_ID=price_HIER_EINFUEGEN
SMTP_HOST=HIER_EINFUEGEN
SMTP_PORT=587
SMTP_USER=HIER_EINFUEGEN
SMTP_PASS=HIER_EINFUEGEN
SMTP_FROM=shield@frederikvonderheyden.de
EOF
```

- [ ] **Step 3: Deploy**

```bash
cd /home/developer/dsgvo-shield
rsync -avz --exclude='.git' --exclude='__pycache__' --exclude='.env' . root@178.105.140.102:/home/developer/dsgvo-shield-new/
ssh root@178.105.140.102 "cd /home/developer/dsgvo-shield-new && docker compose up -d --build --force-recreate"
```

- [ ] **Step 4: Verifiziere Health-Endpoint**

```bash
curl -s https://shield.promptandbuild.de/v1/health
```

Expected: `{"status":"ok",...}`

- [ ] **Step 5: Verifiziere Landing Page zeigt Pricing**

```bash
curl -s https://shield.promptandbuild.de/ | grep "29€"
```

Expected: Pricing-Karte mit "29€/Monat"

- [ ] **Step 6: Verifiziere Checkout-Endpoint (nur wenn Stripe konfiguriert)**

```bash
curl -s -X POST https://shield.promptandbuild.de/v1/checkout
```

Expected: `{"url":"https://checkout.stripe.com/..."}` (oder 503 wenn Stripe noch nicht konfiguriert)

- [ ] **Step 7: Commit und Push**

```bash
git add -A
git push origin main
```
