# DSGVO Shield

Deterministic classification of European personal identifiers for text
pipelines, support systems, CI output, and AI-agent workflows.

## What it returns

Every request receives one decision tier:

- `DETECTED`: a configured identifier or strong contextual signal was confirmed;
- `REVIEW`: a pattern is plausible but needs policy or human review;
- `CLEAR`: no configured detector matched.

`CLEAR` never means that a text is legally guaranteed to be free of personal
data. Detection coverage is limited to the documented categories and country
modules.

## API contract

```json
{
  "text": "IBAN DE89 3704 0044 0532 0130 00",
  "countries": ["de"],
  "context": ""
}
```

```json
{
  "level": "DETECTED",
  "categories": ["IBAN"],
  "category_count": 1,
  "countries": ["de"],
  "request_id": "…",
  "ms": 0.3
}
```

Version 0.4.0 standardizes the public API in English. Beta clients using the
former German field names or decision values should migrate to `/v2`. The
deprecated `/v1` contract remains available during the transition so existing
clients do not silently lose protection.

For managed deployments, release Shield 0.4.0 before updating GuardRail or the
standalone hook to `/v2`. New clients surface an explicit unverified-output
warning if Shield is unavailable or returns an unknown response schema.

## Privacy model

- Input text is processed in memory and is not written to the application
  database or audit log.
- Audit records contain classification metadata, text length, timing, and a
  pseudonymous customer reference.
- Abuse controls store keyed fingerprints instead of raw IP addresses or API
  keys.
- No LLM and no external classification API is called.
- The managed service is hosted in Germany. An AVV/DPA is available for
  business customers.

## Supported countries

Germany, France, the Netherlands, Spain, Italy, Poland, Austria, Belgium,
Portugal, and Sweden. Coverage differs by country because identifiers and
validation algorithms differ.

## Verification

```bash
python3 engine/test_engine.py
python3 engine/test_pentest.py
python3 engine/test_unicode_adversarial.py
python3 engine/red_team_benchmark.py
python3 api/test_db.py
python3 api/test_security.py
python3 api/test_server_security.py
python3 api/test_startup_security.py
```

The engine suite currently contains 400 deterministic cases, including
positive detections, invalid checksums, false-positive resistance, mixed
country input, boundary cases, and realistic technical text. This suite is a
regression corpus, not an independent accuracy benchmark. Production adoption
should include a representative, labeled sample from the intended use case.
The separate internal red-team benchmark contains 60 synthetic hard cases and
currently reports precision 0.903, recall 0.966, and F1 0.933. These figures
are reproducible engineering evidence, not an external certification.

## Deployment requirements

The service requires a persistent SQLite volume and production secrets supplied
through the deployment platform. `SHIELD_SECURITY_HASH_KEY` must be unique per
installation, and `STRIPE_WEBHOOK_SECRET` is mandatory so unsigned or
misconfigured payment events cannot start the service. Known test keys are
disabled by default and can only be seeded explicitly in a test environment.

## Security

See [SECURITY.md](SECURITY.md). Do not submit real personal data, API keys, or
customer text in public issues.

## Licensing

DSGVO Shield uses a dual-license model:

- **AGPL-3.0** for open-source use under the terms in [LICENSE](LICENSE);
- **a separate commercial license** for organizations that require proprietary
  use, managed operation, support, or contractual service terms.

See [COMMERCIAL-LICENSE.md](COMMERCIAL-LICENSE.md) for the commercial licensing
path.
