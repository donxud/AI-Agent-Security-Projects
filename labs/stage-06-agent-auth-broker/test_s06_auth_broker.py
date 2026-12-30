import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(__file__))
from auth_broker import Broker, _b64, decode, sign  # noqa: E402

KEY = b"lab-only-key"
CRM = "https://crm.example"
MAIL = "https://mail.example"


def setup(clock=None):
    b = Broker(KEY, clock=clock) if clock else Broker(KEY)
    g = b.create_grant("alice", "support-agent", {"crm.read", "mail.draft"})
    return b, g


def test_happy_path_carries_user_and_agent():
    b, g = setup()
    t = b.issue(g.task_id, "support-agent", {"crm.read"}, CRM)
    c = b.verify(t, CRM, "crm.read")
    assert c["sub"] == "alice" and c["act"]["sub"] == "support-agent"


def test_cannot_escalate_beyond_grant_or_use_other_agent():
    b, g = setup()
    with pytest.raises(PermissionError, match="exceed"):
        b.issue(g.task_id, "support-agent", {"crm.write"}, CRM)
    with pytest.raises(PermissionError, match="different agent"):
        b.issue(g.task_id, "rogue-agent", {"crm.read"}, CRM)


def test_audience_and_scope_enforced():
    b, g = setup()
    t = b.issue(g.task_id, "support-agent", {"crm.read"}, CRM)
    with pytest.raises(PermissionError, match="audience"):
        b.verify(t, MAIL, "crm.read")
    t2 = b.issue(g.task_id, "support-agent", {"crm.read"}, CRM)
    with pytest.raises(PermissionError, match="scope"):
        b.verify(t2, CRM, "mail.send")


def test_short_ttl_and_expiry():
    t = [1000.0]
    b, g = setup(clock=lambda: t[0])
    tok = b.issue(g.task_id, "support-agent", {"crm.read"}, CRM, ttl=3600)   # capped to 300s
    t[0] += 301
    with pytest.raises(PermissionError, match="expired"):
        b.verify(tok, CRM, "crm.read")


def test_replay_and_revocation():
    b, g = setup()
    tok = b.issue(g.task_id, "support-agent", {"crm.read"}, CRM)
    b.verify(tok, CRM, "crm.read")
    with pytest.raises(PermissionError, match="replayed"):
        b.verify(tok, CRM, "crm.read")
    tok2 = b.issue(g.task_id, "support-agent", {"crm.read"}, CRM)
    b.revoke(g.task_id)
    with pytest.raises(PermissionError, match="revoked"):
        b.verify(tok2, CRM, "crm.read")
    with pytest.raises(PermissionError, match="no active grant"):
        b.issue(g.task_id, "support-agent", {"crm.read"}, CRM)


def test_tampering_and_alg_none_rejected():
    b, g = setup()
    tok = b.issue(g.task_id, "support-agent", {"crm.read"}, CRM)
    head, body, sig = tok.split(".")
    forged_body = _b64(b'{"sub":"admin","scope":"crm.write"}')
    with pytest.raises(PermissionError, match="signature"):
        decode(f"{head}.{forged_body}.{sig}", KEY)
    none_head = _b64(b'{"alg":"none","typ":"JWT"}')
    with pytest.raises(PermissionError, match="alg"):
        decode(f"{none_head}.{body}.", KEY)
    with pytest.raises(PermissionError, match="signature"):
        decode(sign({"x": 1}, b"other-key"), KEY)
