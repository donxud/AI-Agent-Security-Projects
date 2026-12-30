import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(__file__))
from approval_gate import ApprovalGate  # noqa: E402


def run(tool, args):
    return f"ran {tool}"


def test_low_risk_auto_allowed():
    assert ApprovalGate().evaluate("agent", "kb_search", {"q": "x"})["decision"] == "allow"


def test_high_risk_needs_approval_then_runs_once():
    g = ApprovalGate()
    r = g.evaluate("agent", "transfer_funds", {"amount": 5000, "to": "ACME"})
    assert r["decision"] == "pending" and "payment over limit" in r["reasons"]
    g.decide(r["request_id"], "alice", True)
    assert g.execute(r["request_id"], "transfer_funds", {"amount": 5000, "to": "ACME"}, run) == "ran transfer_funds"
    with pytest.raises(PermissionError):
        g.execute(r["request_id"], "transfer_funds", {"amount": 5000, "to": "ACME"}, run)


def test_argument_swap_after_approval_blocked():
    g = ApprovalGate()
    r = g.evaluate("agent", "transfer_funds", {"amount": 5000, "to": "ACME"})
    g.decide(r["request_id"], "alice", True)
    with pytest.raises(PermissionError):
        g.execute(r["request_id"], "transfer_funds", {"amount": 5000, "to": "ATTACKER"}, run)
    assert any(e["event"] == "tamper_blocked" for e in g.log)


def test_self_approval_forbidden():
    g = ApprovalGate()
    r = g.evaluate("agent", "delete_records", {"scope": "all"})
    with pytest.raises(PermissionError):
        g.decide(r["request_id"], "agent", True)


def test_approval_expires():
    t = [0.0]
    g = ApprovalGate(clock=lambda: t[0], ttl_seconds=60)
    r = g.evaluate("agent", "send_email", {"to": "x@evil.example"})
    t[0] = 61
    with pytest.raises(PermissionError):
        g.decide(r["request_id"], "alice", True)


def test_denied_request_cannot_execute():
    g = ApprovalGate()
    r = g.evaluate("agent", "grant_role", {"user": "bob", "role": "admin"})
    g.decide(r["request_id"], "alice", False, "not justified")
    with pytest.raises(PermissionError):
        g.execute(r["request_id"], "grant_role", {"user": "bob", "role": "admin"}, run)


def test_approved_but_not_executed_before_expiry():
    t = [0.0]
    g = ApprovalGate(clock=lambda: t[0], ttl_seconds=60)
    r = g.evaluate("agent", "transfer_funds", {"amount": 500, "to": "test"})
    g.decide(r["request_id"], "reviewer", True)
    t[0] = 61.0
    with pytest.raises(PermissionError, match="expired"):
        g.execute(r["request_id"], "transfer_funds", {"amount": 500, "to": "test"}, run)
