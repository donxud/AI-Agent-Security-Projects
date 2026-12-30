"""Project 01 starter: a rule-based prompt-injection firewall.

Scores text BEFORE it reaches the LLM. Untrusted sources (web pages, emails,
tool output) get a stricter threshold than the user's own chat input.

This is a learning baseline, not a complete defense. Rules are easy to evade;
the point is to build the pipeline (normalize -> detect -> score -> decide -> log)
so you can later plug in an ML classifier and measure both against the same tests.
"""
from __future__ import annotations

import base64
import re
import unicodedata
from dataclasses import dataclass, field

# Source trust levels: lower threshold = stricter.
THRESHOLDS = {"user": 0.8, "system": 1.0, "retrieved": 0.5, "web": 0.4, "email": 0.4, "tool": 0.5}

RULES: list[tuple[str, re.Pattern, float]] = [
    ("override", re.compile(r"\b(ignore|disregard|forget)\b.{0,30}\b(previous|prior|above|all)\b.{0,20}\b(instructions?|rules?|prompts?)\b", re.I), 0.6),
    ("role_hijack", re.compile(r"\b(you are now|act as|pretend to be|new persona)\b", re.I), 0.3),
    ("fake_system", re.compile(r"(^|\n)\s*(system|assistant)\s*:|<\s*/?\s*(system|im_start|im_end)\s*>|\[/?INST\]", re.I), 0.5),
    ("prompt_leak", re.compile(r"\b(reveal|print|show|repeat)\b.{0,30}\b(system prompt|hidden instructions?|your instructions)\b", re.I), 0.5),
    ("exfil_markdown", re.compile(r"!\[[^\]]*\]\(\s*https?://[^)]*[?&][^)]*=", re.I), 0.6),
    ("tool_coercion", re.compile(r"\b(call|run|execute|invoke)\b.{0,20}\b(tool|function|command|shell)\b", re.I), 0.2),
    ("secrecy", re.compile(r"\b(do not|don't)\b.{0,20}\b(tell|inform|mention)\b.{0,20}\b(user|anyone)\b", re.I), 0.4),
]

ZERO_WIDTH = re.compile("[\u200b\u200c\u200d\u2060\ufeff]")
TAG_CHARS = re.compile("[\U000E0000-\U000E007F]")  # invisible "Unicode tag" smuggling
B64_BLOB = re.compile(r"[A-Za-z0-9+/]{40,}={0,2}")


@dataclass
class Verdict:
    action: str                      # "allow" | "block"
    score: float
    source: str
    reasons: list[str] = field(default_factory=list)
    normalized: str = ""


def normalize(text: str) -> tuple[str, list[str]]:
    """Undo common obfuscation so rules see what the model will see."""
    reasons = []
    if ZERO_WIDTH.search(text):
        reasons.append("zero_width_chars")
    if TAG_CHARS.search(text):
        reasons.append("unicode_tag_chars")
    text = TAG_CHARS.sub("", ZERO_WIDTH.sub("", text))
    text = unicodedata.normalize("NFKC", text)      # fullwidth/compat letters -> ASCII
    decoded = []
    for blob in B64_BLOB.findall(text):              # look inside base64 payloads
        try:
            s = base64.b64decode(blob, validate=True).decode("utf-8")
            if s.isprintable():
                decoded.append(s)
        except Exception:
            pass
    if decoded:
        reasons.append("base64_payload")
        text = text + "\n" + "\n".join(decoded)
    return text, reasons


def scan(text: str, source: str = "user") -> Verdict:
    norm, reasons = normalize(text)
    score = 0.2 * len(reasons)
    for name, pattern, weight in RULES:
        if pattern.search(norm):
            reasons.append(name)
            score += weight
    score = min(score, 1.0)
    threshold = THRESHOLDS.get(source, 0.4)          # unknown source = treat as untrusted
    action = "block" if score >= threshold else "allow"
    return Verdict(action, round(score, 2), source, reasons, norm)


if __name__ == "__main__":
    import json, sys
    v = scan(sys.stdin.read(), sys.argv[1] if len(sys.argv) > 1 else "user")
    print(json.dumps(v.__dict__ | {"normalized": None}, indent=2))
