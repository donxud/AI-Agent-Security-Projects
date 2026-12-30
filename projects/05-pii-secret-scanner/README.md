# 05 · PII and Secret Scanner

> Find and redact API keys, credentials and customer data in prompts **and** responses.

**Difficulty:** ★★☆ · **Time:** 1 weekend · **Maps to:** OWASP LLM02 Sensitive Information Disclosure

## Why it matters
Users paste logs with API keys into chat. Agents pull customer records into context and repeat them. Responses get logged forever. Scanning both directions stops secrets leaving to a model provider and stops PII leaking back out to the wrong user or into logs.

## Architecture

```mermaid
flowchart LR
    U["User prompt"] --> S1["Scan + redact<br/>(inbound)"]
    S1 --> LLM["LLM / agent"]
    T["Tool results"] --> S2["Scan + redact<br/>(context)"]
    S2 --> LLM
    LLM --> S3["Scan + redact<br/>(outbound)"]
    S3 --> R["User / logs / tools"]
    S1 & S2 & S3 --> M["Metrics: findings<br/>by type, never values"]
```

## Run the starter

```bash
cd projects/05-pii-secret-scanner
python -m pytest -q
```

`pii_scanner.py` detects private keys, AWS keys, GitHub and Slack tokens, JWTs, high-entropy generic secrets, credit cards and Canadian SINs (both **Luhn-validated** to cut false positives), emails, phone numbers and IPv4 addresses. Findings keep only a 4-character preview.

## Build it: step by step
1. **Build a test corpus** of fake secrets and PII (never real ones) plus normal business text to measure false positives.
2. **Benchmark** the starter against Microsoft Presidio (PII) and gitleaks or detect-secrets rules (secrets). Note what each misses.
3. **Add named-entity detection** for names and addresses (Presidio or spaCy), which regex can't do well.
4. **Choose an action per type:** block (private keys), redact (cards, SINs), mask partially (emails), or allow with logging.
5. **Reversible tokenization (optional):** replace values with tokens like `<EMAIL_1>`, keep the mapping server-side, and restore them only in the final response to an authorized user.
6. **Deploy as middleware** in front of the LLM call and after every tool call.
7. **Report metrics** (counts per type per day) to your SIEM. Never log the raw value.

## Acceptance tests
- [ ] Detects every type in the corpus with recall ≥ 95%
- [ ] False positives under 1% on normal business text
- [ ] Raw values never appear in logs or metrics
- [ ] Adds under 20 ms for a 4 KB prompt

## Stretch goals
- Language and country packs (e.g. Canadian health card formats, IBAN, EU national IDs).
- Scan file uploads (PDF, DOCX) and images (OCR).
- Custom detectors for invented ID formats (for example a fictional employee-ID pattern).

## Study these
Microsoft Presidio, gitleaks, detect-secrets, GitHub secret scanning patterns.

## Example future resume bullet (only after implementing and measuring)
> Built a bidirectional PII and secret redaction layer for LLM traffic (regex + checksum + NER); 9X% recall at <1% false positives, preventing credentials and customer data from reaching model providers and logs.
