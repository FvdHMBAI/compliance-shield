<h1 align="center">Compliance Shield</h1>

[![Part of AgentStack](https://img.shields.io/badge/Part%20of-AgentStack-blue?style=flat-square)](https://github.com/FvdHMBAI/agent-stack)

<p align="center">
  <strong>PII detection for AI agents. No LLM. No cloud. Sub-millisecond.</strong><br>
  Deterministic classification of personal identifiers across 10 EU countries.<br>
  Open source. Self-hosted. Built for GDPR, CCPA, and the EU AI Act.
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-AGPL--3.0-blue.svg" alt="AGPL-3.0"></a>&nbsp;
  <a href="https://github.com/FvdHMBAI/compliance-shield/stargazers"><img src="https://img.shields.io/github/stars/FvdHMBAI/compliance-shield?style=social" alt="GitHub Stars"></a>&nbsp;
  <a href="COMMERCIAL-LICENSE.md"><img src="https://img.shields.io/badge/commercial-available-green.svg" alt="Commercial License"></a>
</p>

<p align="center">
  <a href="#quick-start">Quick Start</a> ·
  <a href="#how-it-works">How It Works</a> ·
  <a href="#10-country-plugins">Countries</a> ·
  <a href="#how-it-compares">Comparison</a> ·
  <a href="#api">API</a> ·
  <a href="#managed-api">Managed API</a>
</p>

---

<p align="center">
  <img src="demo/demo.gif" alt="Compliance Shield Demo" width="700">
</p>

---

## The Problem

Your AI agent processes text that contains personal data. IBANs, tax IDs, social security numbers, phone numbers. Under GDPR, you need to detect it *before* it leaks into logs, LLM prompts, or third-party APIs.

Most PII detection tools call an LLM or a cloud API. That means you're sending personal data to a third party to check if it contains personal data. That defeats the purpose.

Compliance Shield runs locally. No network calls. No LLM inference. Pure deterministic pattern matching with country-specific validation algorithms (checksum verification, format rules, length checks). Classification takes **0.3ms** per request.

```
Input:  "Steuer-ID 65 929 970 489, IBAN DE89 3704 0044 0532 0130 00"

Output: { "level": "DETECTED", "categories": ["TAX_ID", "IBAN"], "ms": 0.3 }
```

## Quick Start

```bash
git clone https://github.com/FvdHMBAI/compliance-shield.git
cd compliance-shield
pip install -r requirements.txt
python3 -m api.server
```

The API is now running at `http://localhost:8000`.

```bash
curl -X POST http://localhost:8000/v2/classify \
  -H "Content-Type: application/json" \
  -d '{"text": "IBAN DE89 3704 0044 0532 0130 00", "countries": ["de"]}'
```

### With Docker

```bash
docker build -t compliance-shield .
docker run -p 8000:8000 -e SHIELD_SECURITY_HASH_KEY=$(openssl rand -hex 32) compliance-shield
```

### With GuardRail

Compliance Shield integrates directly with [GuardRail](https://github.com/FvdHMBAI/guardrail) as the PII detection backend:

```bash
# In guardrail.config.sh
GUARDRAIL_SHIELD_URL="http://localhost:8000"
```

Every command your AI agent runs is now scanned for personal data before execution.

## How It Works

```
Text Input
    │
    ▼
┌─────────────────────────────┐
│  Country Plugin Selector    │  Pick relevant validators
│  (de, fr, nl, es, it, ...)  │  based on countries[] param
└─────────────────────────────┘
    │
    ▼
┌─────────────────────────────┐
│  Pattern Matching Layer     │  Regex + format validation
│  ┌────────────────────┐     │
│  │ IBAN checksum      │     │  Mod-97 verification
│  │ Tax ID digits      │     │  Country-specific algorithm
│  │ SSN format         │     │  Length + structure check
│  │ Phone number       │     │  Prefix + length validation
│  │ Email address      │     │  RFC 5322 pattern
│  └────────────────────┘     │
└─────────────────────────────┘
    │
    ▼
┌─────────────────────────────┐
│  Three-Tier Decision        │
│                             │
│  DETECTED  confirmed match  │
│  REVIEW    needs human eye  │
│  CLEAR     nothing found    │
└─────────────────────────────┘
    │
    ▼
  Audit Log (metadata only, no input text stored)
```

Every classification is deterministic. Same input, same output. No probability scores, no model drift, no surprise reclassifications after a vendor update.

## 10 Country Plugins

| Country | Identifiers | Validation |
|---|---|---|
| Germany | IBAN, Tax ID, SSN, ID card, passport, phone | Checksum, format, prefix |
| France | IBAN, INSEE/NIR, tax number, passport, phone | Key verification, format |
| Netherlands | IBAN, BSN, passport, phone | 11-check algorithm |
| Spain | IBAN, DNI/NIE, tax number, passport, phone | Letter algorithm, checksum |
| Italy | IBAN, Codice Fiscale, passport, phone | Complex checksum (16 chars) |
| Poland | IBAN, PESEL, NIP, passport, phone | Modulo checks, date validation |
| Austria | IBAN, tax number (TIN), passport, phone | Format + prefix validation |
| Belgium | IBAN, national number, passport, phone | Modulo 97 check |
| Portugal | IBAN, NIF, citizen card, passport, phone | Check digit algorithm |
| Sweden | IBAN, personnummer, passport, phone | Luhn algorithm + date check |

Adding a country plugin is one Python file. See `engine/laender/` for examples.

## How It Compares

| | Compliance Shield | AWS Comprehend | Google DLP | Microsoft Presidio | SpaCy PII |
|---|---|---|---|---|---|
| **Runs locally** | Yes | No (AWS) | No (GCP) | Yes | Yes |
| **Needs LLM/ML** | No | Yes | Yes | Yes (NER) | Yes (NER) |
| **Latency** | 0.3ms | 50-200ms | 50-200ms | 10-50ms | 5-20ms |
| **EU country depth** | 10 countries, checksums | Generic | Generic | Some | Generic |
| **Checksum validation** | Yes (IBAN, Tax ID, BSN, ...) | No | No | Partial | No |
| **Deterministic** | Yes | No | No | Partial | No |
| **Audit trail** | Built-in | CloudTrail | Cloud Audit | No | No |
| **GDPR-safe by design** | No data leaves your server | Data goes to AWS | Data goes to GCP | Yes | Yes |
| **Cost** | Free (AGPL) | Pay per request | Pay per request | Free | Free |

**They solve different problems.** Cloud PII tools use ML to find unstructured personal data in free text (names, addresses). Compliance Shield uses deterministic algorithms to validate structured identifiers (IBANs, tax IDs, social security numbers). For regulated environments, you want both: ML for coverage, deterministic validation for auditability.

## API

### POST /v2/classify

```json
{
  "text": "IBAN DE89 3704 0044 0532 0130 00",
  "countries": ["de"],
  "context": ""
}
```

Response:

```json
{
  "level": "DETECTED",
  "categories": ["IBAN"],
  "category_count": 1,
  "countries": ["de"],
  "request_id": "a1b2c3",
  "ms": 0.3
}
```

### Decision tiers

| Tier | Meaning |
|---|---|
| `DETECTED` | Confirmed match with checksum/format validation |
| `REVIEW` | Pattern match but validation inconclusive |
| `CLEAR` | No configured detector matched |

`CLEAR` does not mean "no personal data". It means no configured detector fired. Coverage is limited to the documented categories and country modules.

## Privacy Model

- Input text is processed in memory. **Never written** to the database or audit log.
- Audit records contain classification metadata, text length, timing, and a pseudonymous reference.
- Abuse controls store keyed fingerprints, not raw IP addresses or API keys.
- No LLM. No external API. No data leaves your infrastructure.
- The managed service is hosted in Germany. AVV/DPA available.

## Verification

```bash
python3 engine/test_engine.py              # 400 deterministic cases
python3 engine/test_pentest.py             # Adversarial evasion attempts
python3 engine/test_unicode_adversarial.py # Unicode normalization attacks
python3 engine/red_team_benchmark.py       # 60 hard synthetic cases
python3 api/test_db.py                     # Database layer
python3 api/test_security.py               # API security
python3 api/test_server_security.py        # Server hardening
python3 api/test_startup_security.py       # Boot-time checks
```

**400 test cases.** Positive detections, invalid checksums, false-positive resistance, mixed-country input, boundary cases, realistic technical text.

**Red team benchmark:** Precision 0.903, Recall 0.966, F1 0.933 on 60 synthetic hard cases. These are reproducible engineering figures, not an external certification.

## Managed API

Self-hosting is free under AGPL-3.0. If you would rather not operate it, the same
engine runs as a hosted API at
[shield.promptandbuild.de](https://shield.promptandbuild.de) for **EUR 29/month**:

| Included | Detail |
|---|---|
| Hosted engine | Same code as this repository, hosted in Germany |
| All 10 country modules | No per-country surcharge |
| API key by email | Delivered automatically after checkout via Stripe |
| No input-text retention | Audit records hold metadata only, never your text |
| AVV/DPA | Available for business use, on request |
| Support | Email, best effort |

Limits per key, enforced by the API:

| Limit | Value |
|---|---|
| Classifications | 1,000 per day |
| Client IPs per key | 5 per calendar day |
| Requests per IP | 60 per minute |
| Request body | 64 KB |
| Text length | 50,000 characters |

The IP limit exists to make key sharing visible, and it is the one to watch if you
run Shield from an autoscaler or a CI runner pool. Talk to us before you do; higher
limits are arranged per customer, not self-service.

**Not included at this price:** no uptime SLA, no guaranteed response time, no PDF
compliance reports, no custom country plugins. Ask if you need any of it, but do
not assume it is in the box.

## Security

See [SECURITY.md](SECURITY.md). Do not submit real personal data, API keys, or customer text in public issues.

## Part of AgentStack

Compliance Shield is free for open-source use. For teams that need the full governance stack (GuardRail Pro + Compliance Shield + priority support), see [AgentStack Pro](https://github.com/FvdHMBAI/agent-stack/blob/main/BUNDLE.md) (EUR 79/dev/month).

## License

Compliance Shield uses a dual-license model:

- **AGPL-3.0** for open-source use under the terms in [LICENSE](LICENSE)
- **Commercial license** for proprietary use, managed operation, or contractual terms. See [COMMERCIAL-LICENSE.md](COMMERCIAL-LICENSE.md)

---

<p align="center">
  Built by <a href="https://promptandbuild.de">Prompt & Build</a>.<br>
  Part of <a href="https://github.com/FvdHMBAI/agent-stack">AgentStack</a> — the complete governance layer for AI agents.
</p>

<p align="center">
  If Compliance Shield helps you stay compliant, consider giving it a <a href="https://github.com/FvdHMBAI/compliance-shield">star</a>. It helps others find it.
</p>
