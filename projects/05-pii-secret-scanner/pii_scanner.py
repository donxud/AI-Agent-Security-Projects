"""Project 05 starter: find and redact secrets and PII in prompts and responses.

Runs on BOTH directions: before text goes to the model (prompt) and before the
model's answer reaches the user, logs or a tool (response).

Detectors = regex + a validator (Luhn checksum, entropy) to cut false positives.
For production-grade PII, compare against Microsoft Presidio; for secrets,
compare against gitleaks / detect-secrets rule sets.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass


def luhn_ok(digits: str) -> bool:
    d = [int(c) for c in digits if c.isdigit()]
    if len(d) < 9:
        return False
    total = 0
    for i, n in enumerate(reversed(d)):
        if i % 2:
            n *= 2
            n -= 9 if n > 9 else 0
        total += n
    return total % 10 == 0


def entropy(s: str) -> float:
    return -sum(s.count(c) / len(s) * math.log2(s.count(c) / len(s)) for c in set(s)) if s else 0.0


DETECTORS: list[tuple[str, re.Pattern, object]] = [
    ("PRIVATE_KEY", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----[\s\S]+?-----END (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----"), None),
    ("AWS_ACCESS_KEY", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"), None),
    ("GITHUB_TOKEN", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b"), None),
    ("SLACK_TOKEN", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b"), None),
    ("JWT", re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b"), None),
    ("GENERIC_API_KEY", re.compile(r"(?i)\b(?:api[_-]?key|secret|token|password)\b\s*[:=]\s*['\"]?([A-Za-z0-9_\-/+]{16,})"),
     lambda m: entropy(m.group(1)) > 3.5),
    ("CREDIT_CARD", re.compile(r"\b(?:\d[ -]?){13,19}\b"), lambda m: luhn_ok(m.group(0))),
    ("CA_SIN", re.compile(r"\b\d{3}[ -]?\d{3}[ -]?\d{3}\b"), lambda m: luhn_ok(m.group(0))),
    ("EMAIL", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), None),
    ("PHONE", re.compile(r"(?<!\d)(?:\+?1[ .-]?)?\(?\d{3}\)?[ .-]\d{3}[ .-]\d{4}(?!\d)"), None),
    ("IPV4", re.compile(r"\b(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)\b"), None),
]


@dataclass
class Finding:
    kind: str
    start: int
    end: int
    preview: str       # never log the full value


def scan(text: str, kinds: set[str] | None = None) -> list[Finding]:
    found: list[Finding] = []
    taken: list[tuple[int, int]] = []
    for kind, rx, validate in DETECTORS:               # order matters: specific before generic
        if kinds and kind not in kinds:
            continue
        for m in rx.finditer(text):
            s, e = m.span()
            if any(s < te and e > ts for ts, te in taken):
                continue
            if validate and not validate(m):
                continue
            val = m.group(0)
            found.append(Finding(kind, s, e, val[:4] + "…" if len(val) > 4 else "…"))
            taken.append((s, e))
    return sorted(found, key=lambda f: f.start)


def redact(text: str, kinds: set[str] | None = None) -> tuple[str, list[Finding]]:
    findings = scan(text, kinds)
    out = text
    for f in sorted(findings, key=lambda f: f.start, reverse=True):
        out = out[: f.start] + f"[REDACTED:{f.kind}]" + out[f.end:]
    return out, findings
