"""Project 13 starter: stop runaway agents before they burn money or cause damage.

Wrap every model call and tool call with `breaker.record_*()`. The breaker trips
(raises BreakerTripped) on any of:
  - too many steps, tokens, dollars or seconds for one task
  - the same tool call repeated N times in a row (loop)
  - a short cycle such as A,B,A,B,A,B (oscillation)
  - too many consecutive tool errors
  - token spend rate spike (e.g. a prompt that makes the model emit huge outputs)

After tripping, the task stays OPEN (blocked) until a human resets it.
"""
from __future__ import annotations

import hashlib
import json
import time
from collections import deque
from dataclasses import dataclass, field


class BreakerTripped(RuntimeError):
    pass


@dataclass
class Budget:
    max_steps: int = 50
    max_tokens: int = 200_000
    max_cost_usd: float = 5.00
    max_seconds: float = 600
    max_repeat: int = 3
    max_consecutive_errors: int = 4
    max_tokens_per_minute: int = 100_000


@dataclass
class CircuitBreaker:
    budget: Budget = field(default_factory=Budget)
    clock: object = time.monotonic
    steps: int = 0
    tokens: int = 0
    cost: float = 0.0
    errors: int = 0
    state: str = "closed"           # closed = running, open = tripped
    reason: str = ""

    def __post_init__(self):
        self.started = self.clock()
        self.recent_calls: deque = deque(maxlen=12)
        self.token_window: deque = deque()

    def _trip(self, reason: str):
        self.state, self.reason = "open", reason
        raise BreakerTripped(reason)

    def _guard(self):
        if self.state == "open":
            raise BreakerTripped(f"already tripped: {self.reason}")
        if self.clock() - self.started > self.budget.max_seconds:
            self._trip("time budget exceeded")

    def record_llm(self, prompt_tokens: int, completion_tokens: int, usd_per_1k: float = 0.01):
        self._guard()
        n = prompt_tokens + completion_tokens
        self.tokens += n
        self.cost += n / 1000 * usd_per_1k
        now = self.clock()
        self.token_window.append((now, n))
        while self.token_window and now - self.token_window[0][0] > 60:
            self.token_window.popleft()
        if self.tokens > self.budget.max_tokens:
            self._trip("token budget exceeded")
        if self.cost > self.budget.max_cost_usd:
            self._trip("cost budget exceeded")
        if sum(t for _, t in self.token_window) > self.budget.max_tokens_per_minute:
            self._trip("token burn rate too high")

    def record_tool(self, name: str, args: dict, ok: bool = True):
        self._guard()
        self.steps += 1
        if self.steps > self.budget.max_steps:
            self._trip("step budget exceeded")
        sig = hashlib.sha256(json.dumps([name, args], sort_keys=True).encode()).hexdigest()[:12]
        self.recent_calls.append(sig)
        r = list(self.recent_calls)
        if len(r) >= self.budget.max_repeat and len(set(r[-self.budget.max_repeat:])) == 1:
            self._trip(f"loop: {name} repeated {self.budget.max_repeat}x with same args")
        if len(r) >= 6 and r[-6:] == r[-2:] * 3 and r[-1] != r[-2]:
            self._trip("oscillation between two calls")
        self.errors = 0 if ok else self.errors + 1
        if self.errors >= self.budget.max_consecutive_errors:
            self._trip("too many consecutive tool errors")

    def reset(self, approver: str):
        """Human-only. Log who reset it (Project 10)."""
        self.state, self.reason, self.errors = "closed", f"reset by {approver}", 0
        self.recent_calls.clear()
