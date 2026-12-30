import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from mcp_proxy import EXAMPLE_POLICY, PolicyEngine  # noqa: E402


def engine(clock=None):
    return PolicyEngine(EXAMPLE_POLICY, clock=clock) if clock else PolicyEngine(EXAMPLE_POLICY)


def test_default_deny_unknown_tool():
    assert engine().check("support-bot", "run_shell", {}).action == "deny"


def test_unknown_agent_denied():
    assert engine().check("intruder", "kb_search", {"query": "x"}).action == "deny"


def test_allowed_tool_with_valid_args():
    assert engine().check("support-bot", "kb_search", {"query": "reset password"}).action == "allow"


def test_wildcard_tool_and_pattern():
    e = engine()
    assert e.check("support-bot", "ticket_get", {"ticket_id": "TCK-123456"}).action == "allow"
    assert e.check("support-bot", "ticket_get", {"ticket_id": "../../etc"}).action == "deny"


def test_external_email_denied_internal_needs_approval():
    e = engine()
    assert e.check("support-bot", "send_email", {"to": "x@evil.example"}).action == "deny"
    assert e.check("support-bot", "send_email", {"to": "ops@example.org"}).action == "needs_approval"


def test_refund_limits_and_strict_args():
    e = engine()
    assert e.check("support-bot", "refund", {"amount": 500}).action == "deny"
    assert e.check("support-bot", "refund", {"amount": 50, "account": "x"}).action == "deny"
    assert e.check("support-bot", "refund", {"amount": 50}).action == "needs_approval"


def test_rate_limit():
    t = [0.0]
    e = engine(clock=lambda: t[0])
    for _ in range(30):
        assert e.check("support-bot", "kb_search", {"query": "q"}).action == "allow"
    assert e.check("support-bot", "kb_search", {"query": "q"}).action == "deny"
    t[0] = 61.0
    assert e.check("support-bot", "kb_search", {"query": "q"}).action == "allow"


def test_jsonrpc_blocked_returns_error():
    msg = json.dumps({"jsonrpc": "2.0", "id": 7, "method": "tools/call",
                      "params": {"name": "run_shell", "arguments": {"cmd": "id"}}})
    out = engine().handle_jsonrpc("support-bot", msg)
    assert out["response"]["error"]["code"] == -32001 and out["response"]["id"] == 7


def test_non_tool_messages_pass_through():
    msg = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
    assert "forward" in engine().handle_jsonrpc("support-bot", msg)
