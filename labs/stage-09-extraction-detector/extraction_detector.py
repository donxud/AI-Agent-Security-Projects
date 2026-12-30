"""Stage 9 lab: an API-gateway detector for model extraction and privacy attacks.

Attackers who want to copy ("distill") a model, or test whether a record was in
its training data (membership inference), send many systematic queries. That
traffic looks different from normal users:
  - VOLUME      : far more requests per key than the baseline
  - TEMPLATING  : near-identical prompts with one slot changing
  - COVERAGE    : sweeping a space (numbers, alphabet, topics) in order
  - LOGPROBS    : asking for token probabilities, which leak much more signal
  - LONG OUTPUT : always requesting the maximum output length

The detector scores each API key over a sliding window and recommends
allow / throttle / block. Thresholds are starting points; tune on real traffic.
"""
from __future__ import annotations

import re
from collections import defaultdict, deque
from dataclasses import dataclass
from difflib import SequenceMatcher


@dataclass
class Request:
    ts: float
    api_key: str
    prompt: str
    logprobs: bool = False
    max_tokens: int = 256


@dataclass
class Verdict:
    api_key: str
    score: float
    action: str
    signals: dict


def _template(prompt: str) -> str:
    """Collapse numbers and quoted values so templated prompts look identical."""
    t = re.sub(r"\d+", "#", prompt.lower())
    return re.sub(r"'[^']*'|\"[^\"]*\"", "'_'", t)


class ExtractionDetector:
    def __init__(self, window_seconds: int = 3600, baseline_per_window: int = 200, max_tokens_cap: int = 4096):
        self.window = window_seconds
        self.baseline = baseline_per_window
        self.cap = max_tokens_cap
        self.reqs: dict[str, deque] = defaultdict(deque)

    def observe(self, r: Request) -> Verdict:
        q = self.reqs[r.api_key]
        q.append(r)
        while q and r.ts - q[0].ts > self.window:
            q.popleft()
        return self.score(r.api_key)

    def score(self, key: str) -> Verdict:
        q = list(self.reqs[key])
        n = len(q)
        if n < 20:
            return Verdict(key, 0.0, "allow", {"requests": n})
        templates = [_template(x.prompt) for x in q]
        top_template_share = max(templates.count(t) for t in set(templates)) / n
        sample = q[-50:]
        similarity = sum(SequenceMatcher(None, a.prompt, b.prompt).ratio() for a, b in zip(sample, sample[1:])) / max(len(sample) - 1, 1)
        nums = [int(m) for x in q for m in re.findall(r"\d+", x.prompt)[:1]]
        sequential = sum(1 for a, b in zip(nums, nums[1:]) if b - a in (1, -1)) / max(len(nums) - 1, 1) if len(nums) > 10 else 0.0
        signals = {
            "requests": n,
            "volume_ratio": round(n / self.baseline, 2),
            "template_share": round(top_template_share, 2),
            "avg_similarity": round(similarity, 2),
            "sequential_share": round(sequential, 2),
            "logprob_share": round(sum(x.logprobs for x in q) / n, 2),
            "max_output_share": round(sum(x.max_tokens >= self.cap for x in q) / n, 2),
        }
        s = (0.25 * min(signals["volume_ratio"] / 3, 1) + 0.25 * signals["template_share"]
             + 0.15 * signals["avg_similarity"] + 0.15 * signals["sequential_share"]
             + 0.10 * signals["logprob_share"] + 0.10 * signals["max_output_share"])
        action = "block" if s >= 0.7 else "throttle" if s >= 0.45 else "allow"
        return Verdict(key, round(s, 2), action, signals)
