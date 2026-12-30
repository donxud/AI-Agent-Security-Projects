"""Stage 5 lab: privacy middleware for LLM APIs.

1. TOKENIZATION VAULT - replace sensitive values with random UUID tokens before
   the prompt leaves your network; restore them in the response only for an
   authorized caller. The model provider never sees the real values.
   Same value -> same token within a session, so the model can still reason
   ("<EMAIL_1> wrote to <EMAIL_2>").
2. DIFFERENTIAL PRIVACY  - when an agent answers aggregate questions over
   personal data ("how many customers in one city churned?"), add calibrated
   Laplace noise so no single person's presence can be inferred, and track a
   privacy budget (epsilon) per analyst.

Uses Project 05's detector if present; falls back to a tiny email/phone regex.
"""
from __future__ import annotations

import hmac
import hashlib
import math
import random
import re
import uuid

try:
    import os, sys
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "projects", "05-pii-secret-scanner"))
    from pii_scanner import scan as _scan  # type: ignore
except Exception:  # pragma: no cover
    _scan = None

_FALLBACK = [("EMAIL", re.compile(r"\b[\w.%+-]+@[\w.-]+\.[A-Za-z]{2,}\b")),
             ("PHONE", re.compile(r"\b\d{3}[ .-]\d{3}[ .-]\d{4}\b"))]


def _find(text: str):
    if _scan:
        return [(f.kind, f.start, f.end) for f in _scan(text)]
    out = []
    for kind, rx in _FALLBACK:
        out += [(kind, m.start(), m.end()) for m in rx.finditer(text)]
    return sorted(out, key=lambda x: x[1])


class TokenVault:
    def __init__(self):
        self._by_token: dict[str, str] = {}
        self._by_value: dict[str, str] = {}

    def tokenize(self, text: str) -> str:
        out = text
        for kind, s, e in sorted(_find(text), key=lambda x: x[1], reverse=True):
            value = text[s:e]
            tok = self._by_value.get(value)
            if tok is None:
                tok = f"<{kind}_{uuid.uuid4().hex[:8]}>"
                self._by_value[value], self._by_token[tok] = tok, value
            out = out[:s] + tok + out[e:]
        return out

    def detokenize(self, text: str, authorized: bool) -> str:
        if not authorized:
            return text
        return re.sub(r"<[A-Z_]+_[0-9a-f]{8}>", lambda m: self._by_token.get(m.group(0), m.group(0)), text)


def pseudonym(value: str, key: bytes) -> str:
    """Deterministic keyed pseudonym (HMAC) for joining records across sessions without the raw value."""
    return hmac.new(key, value.encode(), hashlib.sha256).hexdigest()[:16]


class DPCounter:
    """Laplace mechanism for counting queries (sensitivity 1) with a per-analyst epsilon budget."""

    def __init__(self, total_epsilon: float = 1.0, rng: random.Random | None = None):
        self.remaining = total_epsilon
        self.rng = rng or random.SystemRandom()

    def _laplace(self, scale: float) -> float:
        u = self.rng.random() - 0.5
        return -scale * math.copysign(1, u) * math.log(1 - 2 * abs(u))

    def noisy_count(self, true_count: int, epsilon: float) -> int:
        if epsilon <= 0 or epsilon > self.remaining:
            raise PermissionError("privacy budget exhausted")
        self.remaining -= epsilon
        return max(0, round(true_count + self._laplace(1.0 / epsilon)))
