import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(__file__))
from circuit_breaker import Budget, BreakerTripped, CircuitBreaker  # noqa: E402


def test_normal_task_completes():
    b = CircuitBreaker()
    for i in range(10):
        b.record_llm(500, 200)
        b.record_tool("kb_search", {"q": f"q{i}"})
    assert b.state == "closed"


def test_identical_repeat_trips():
    b = CircuitBreaker()
    b.record_tool("fetch", {"url": "x"})
    b.record_tool("fetch", {"url": "x"})
    with pytest.raises(BreakerTripped, match="loop"):
        b.record_tool("fetch", {"url": "x"})


def test_oscillation_trips():
    b = CircuitBreaker(Budget(max_repeat=10))
    with pytest.raises(BreakerTripped, match="oscillation"):
        for _ in range(3):
            b.record_tool("open", {"f": 1})
            b.record_tool("close", {"f": 1})


def test_token_and_cost_budgets():
    with pytest.raises(BreakerTripped, match="token budget"):
        CircuitBreaker(Budget(max_tokens=1000, max_tokens_per_minute=10**9)).record_llm(800, 400)
    with pytest.raises(BreakerTripped, match="cost"):
        CircuitBreaker(Budget(max_cost_usd=0.01)).record_llm(1000, 1000, usd_per_1k=0.01)


def test_burn_rate_trips():
    t = [0.0]
    b = CircuitBreaker(Budget(max_tokens_per_minute=10_000), clock=lambda: t[0])
    with pytest.raises(BreakerTripped, match="burn rate"):
        for _ in range(5):
            t[0] += 5
            b.record_llm(1000, 2000)


def test_time_budget_and_stays_open_until_reset():
    t = [0.0]
    b = CircuitBreaker(Budget(max_seconds=10), clock=lambda: t[0])
    t[0] = 11
    with pytest.raises(BreakerTripped, match="time"):
        b.record_tool("x", {})
    with pytest.raises(BreakerTripped, match="already tripped"):
        b.record_tool("y", {})
    b.reset("alice")
    b.started = t[0]
    b.record_tool("y", {})
    assert b.state == "closed"


def test_consecutive_errors_trip():
    b = CircuitBreaker()
    with pytest.raises(BreakerTripped, match="errors"):
        for i in range(4):
            b.record_tool("api", {"i": i}, ok=False)
