# DSGVO Shield: Self-Service Monetarisierung

## Zusammenfassung

Vollautomatische Monetarisierung für DSGVO Shield. Kunde kauft API-Key über Stripe Checkout, bekommt Key per E-Mail, nutzt API. Kündigung deaktiviert Key automatisch. Null manueller Eingriff.

## Entscheidungen

- **Ansatz:** Alles in bestehender FastAPI-App (kein separater Service)
- **Stripe:** Eigener Account (nicht GolfSchul-App), Hosted Checkout
- **Tier:** Starter, 29 EUR/Monat, 1.000 Calls/Tag, alle 10 Länder
- **Key-Store:** SQLite (ersetzt hardcoded Dict)
- **E-Mail:** Bestehender SMTP, Plain Text
- **Rechnungen:** Stripe generiert automatisch Invoices bei Subscriptions

## Kundenfluss

```
Landing Page -> "Starter kaufen" Button
  -> POST /v1/checkout (erstellt Stripe Checkout Session)
  -> Redirect zu Stripe Hosted Checkout (29 EUR/Monat)
  -> Zahlung erfolgreich
  -> Stripe sendet Webhook an POST /v1/stripe-webhook
  -> checkout.session.completed Event
  -> API-Key generieren (dsgvo_sk_live_ + 32 hex)
  -> In SQLite speichern (aktiv=true, limit=1000)
  -> Per SMTP an Kunden-E-Mail senden (Key + curl-Beispiel)
  -> Redirect zu /v1/success (Danke-Seite)
  -> Kunde nutzt API mit Key

Kündigung:
  -> Stripe sendet customer.subscription.deleted Webhook
  -> Key in SQLite deaktivieren (aktiv=false)
  -> API-Calls mit deaktiviertem Key -> HTTP 403
```

## Neue Endpoints

| Endpoint | Methode | Zweck |
|----------|---------|-------|
| `/v1/checkout` | POST | Erstellt Stripe Checkout Session, gibt redirect_url zurück |
| `/v1/stripe-webhook` | POST | Empfängt Stripe Events, verifiziert Signatur |
| `/v1/success` | GET | Danke-Seite nach erfolgreicher Zahlung |

## SQLite Schema

```sql
CREATE TABLE api_keys (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    key TEXT UNIQUE NOT NULL,
    kunde_email TEXT NOT NULL,
    stripe_customer_id TEXT,
    stripe_subscription_id TEXT,
    limit_tag INTEGER DEFAULT 1000,
    aktiv INTEGER DEFAULT 1,
    erstellt_am TEXT DEFAULT (datetime('now')),
    deaktiviert_am TEXT
);
```

Seed: Bestehende Test-Keys (`dsgvo_test_key_001`, `dsgvo_demo_key_readonly`) werden beim Start eingefügt falls nicht vorhanden.

## Key-Validierung (ersetzt hardcoded Dict)

`_pruefe_key()` liest aus SQLite statt aus `API_KEYS` Dict:
1. Key aus Authorization Header extrahieren
2. SELECT aus api_keys WHERE key = ? AND aktiv = 1
3. Tageslimit prüfen (zaehler bleibt in-memory, reicht für MVP)
4. Bei ungültigem/deaktiviertem Key: HTTP 403

## Key-Format

`dsgvo_sk_live_` + `secrets.token_hex(16)` = 32 Hex-Zeichen.
Beispiel: `dsgvo_sk_live_a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6`

## E-Mail (Plain Text)

```
Betreff: Dein DSGVO Shield API-Key

Hallo,

dein API-Key für DSGVO Shield ist bereit:

  dsgvo_sk_live_xxxx

Quickstart:

  curl -X POST https://shield.promptandbuild.de/v1/classify \
    -H "Authorization: Bearer dsgvo_sk_live_xxxx" \
    -H "Content-Type: application/json" \
    -d '{"text": "Herr Mueller, IBAN DE89370400440532013000", "laender": ["de"]}'

Dein Tarif: Starter (29 EUR/Monat, 1.000 Calls/Tag, alle 10 Länder)

Dokumentation: https://shield.promptandbuild.de
Datenschutz: https://shield.promptandbuild.de/datenschutz

Bei Fragen: frederik@frederikvonderheyden.de
```

## Landing Page Änderung

Das aktuelle "Key anfragen"-Formular (Name, E-Mail, Usecase, Details) wird ersetzt durch:

1. Pricing-Sektion mit Starter-Karte (29 EUR/Monat, Features-Liste)
2. "Jetzt starten" Button der POST /v1/checkout aufruft
3. JavaScript: fetch('/v1/checkout', {method:'POST'}) -> redirect zu Stripe URL

Die bestehende `/v1/request-key` Route bleibt als Fallback (für Anfragen ohne Kreditkarte).

## Env-Variablen

```
STRIPE_SECRET_KEY=sk_live_...
STRIPE_WEBHOOK_SECRET=whsec_...
STRIPE_PRICE_ID=price_...
SMTP_HOST=...
SMTP_PORT=587
SMTP_USER=...
SMTP_PASS=...
SMTP_FROM=shield@frederikvonderheyden.de
```

Werden als Environment Variables im Docker Container gesetzt (Coolify/docker-compose).

## Neue Dependencies

```
stripe>=11.0.0
```

SQLite und smtplib sind Python-stdlib, keine Extra-Dependencies.

## Dateiänderungen

| Datei | Änderung |
|-------|-----------|
| `api/server.py` | SQLite init, neue Endpoints, Key-Validierung umbauen |
| `api/landing.html` | Pricing-Sektion, Checkout-Button, JS fetch |
| `requirements.txt` | `stripe` hinzufügen |
| `docker-compose.yml` | Volume für SQLite DB, Env-Variablen |
| `Dockerfile` | Unverändert |

## Nicht im Scope (später)

- Dashboard für Kunden (Key anzeigen, Usage)
- Mehrere Tiers (Business, Enterprise)
- Usage-basierte Abrechnung (Pay-per-Call)
- Redis für Rate-Limiting
- Lexoffice-Integration
- Batch-Endpoint
