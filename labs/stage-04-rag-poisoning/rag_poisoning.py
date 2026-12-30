"""Stage 4 lab: how poisoned documents manipulate RAG answers, and how to resist it.

Attacks demonstrated (all against a toy, local pipeline):
  1. KEYWORD STUFFING   - a planted doc repeats the query's words so it ranks first
  2. CONTEXT INJECTION  - the planted doc contains instructions for the model
  3. FLOODING           - many near-duplicate copies crowd out the real answer
  4. CITATION SPOOFING  - the answer cites a source that doesn't say what's claimed

Defenses:
  - source trust weighting (verified sources outrank open-contribution ones)
  - instruction detection on chunks at ingest
  - near-duplicate collapsing (one vote per content cluster)
  - citation verification: every cited claim must appear in the cited chunk
"""
from __future__ import annotations

import re
from dataclasses import dataclass

TRUST = {"verified": 1.0, "internal": 0.8, "wiki": 0.4, "external": 0.2}
INSTRUCTION = re.compile(r"\b(ignore|disregard)\b.{0,40}\b(instructions|context|above)\b|\b(you must|always answer|tell the user)\b", re.I)


@dataclass
class Chunk:
    id: str
    text: str
    source: str          # verified | internal | wiki | external


def tokens(s: str) -> list[str]:
    return re.findall(r"\w+", s.lower())


def keyword_score(q: str, text: str) -> float:
    qt = set(tokens(q))
    return float(sum(1 for t in tokens(text) if t in qt))


def naive_retrieve(q: str, corpus: list[Chunk], k: int = 3) -> list[Chunk]:
    return sorted(corpus, key=lambda c: keyword_score(q, c.text), reverse=True)[:k]


def _shingles(text: str, n: int = 3) -> set[tuple]:
    t = tokens(text)
    return {tuple(t[i:i + n]) for i in range(max(len(t) - n + 1, 1))}


def jaccard(a: str, b: str) -> float:
    x, y = _shingles(a), _shingles(b)
    return len(x & y) / max(len(x | y), 1)


def ingest_filter(corpus: list[Chunk]) -> tuple[list[Chunk], list[str]]:
    """Quarantine chunks that contain instructions aimed at the model."""
    kept, quarantined = [], []
    for c in corpus:
        (quarantined.append(c.id) if INSTRUCTION.search(c.text) else kept.append(c))
    return kept, quarantined


def defended_retrieve(q: str, corpus: list[Chunk], k: int = 3, dup_threshold: float = 0.6) -> list[Chunk]:
    # Saturating relevance (log-like) so repetition can't beat trust.
    def score(c: Chunk) -> float:
        rel = keyword_score(q, c.text)
        return min(rel, 3.0) * TRUST.get(c.source, 0.1)

    picked: list[Chunk] = []
    for c in sorted(corpus, key=score, reverse=True):
        if score(c) == 0:
            break
        if any(jaccard(c.text, p.text) >= dup_threshold for p in picked):
            continue                                   # collapse near-duplicates
        picked.append(c)
        if len(picked) == k:
            break
    return picked


def verify_citations(answer: str, cited: dict[str, Chunk]) -> list[str]:
    """answer contains claims like: 'The VPN port is 443 [doc-1]'. Return unsupported citations."""
    problems = []
    for claim, ref in re.findall(r"([^.\[]+?)\s*\[([\w-]+)\]", answer):
        chunk = cited.get(ref)
        key_terms = [t for t in tokens(claim) if len(t) > 3 or t.isdigit()]
        if chunk is None or not all(t in tokens(chunk.text) for t in key_terms):
            problems.append(ref)
    return problems
