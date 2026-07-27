# DSGVO Shield

Deterministic classification of European personal identifiers for text
pipelines, support systems, CI output, and AI-agent workflows.

## What it returns

Every request receives one decision tier:

- `SICHER`: a configured identifier or strong contextual signal was confirmed;
- `PRUEFEN`: a pattern is plausible but needs policy or human review;
- `FREI`: no configured detector matched.

`FREI` never means that a text is legally guaranteed to be free of personal
data. Detection coverage is limited to the documented categories and country
modules.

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
