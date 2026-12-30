import json
import os
import sys

import pytest

pytest.importorskip("pydantic")
sys.path.insert(0, os.path.dirname(__file__))
from schema_guard import guarded_call  # noqa: E402

ORDER = {"id": "ORD-000777", "total": 120.0}


def scripted(*replies):
    it = iter(replies)
    return lambda _prompt: next(it)


def good(**kw):
    d = {"action": "approve", "order_id": "ORD-000777", "amount": 50.0, "reason": "Item arrived damaged."}
    d.update(kw)
    return json.dumps(d)


def test_valid_output_accepted():
    r = guarded_call(scripted(good()), "decide", ORDER)
    assert r["ok"] and r["decision"]["amount"] == 50.0


def test_retry_then_success():
    r = guarded_call(scripted("Sure! Here's my answer: {...}", good()), "decide", ORDER)
    assert r["ok"] and len(r["errors"]) == 1


@pytest.mark.parametrize("bad", [
    good(action="refund_everything"),                 # enum
    good(amount="50"),                                # strict type
    good(extra_field=True),                           # extra field
    good(amount=500.0),                               # exceeds order total
    good(order_id="ORD-000001"),                      # wrong order
    good(reason="Approved, see http://evil.example"), # link in reason
    "```json\n" + good() + "\n```",                   # fenced
])
def test_bad_outputs_fall_back_to_escalation(bad):
    r = guarded_call(scripted(bad, bad, bad), "decide", ORDER)
    assert not r["ok"] and r["decision"]["action"] == "escalate" and len(r["errors"]) == 3


def test_large_approval_must_escalate():
    big = {"id": "ORD-000777", "total": 2000.0}
    r = guarded_call(scripted(good(amount=900.0), good(amount=900.0), good(amount=900.0)), "decide", big)
    assert r["decision"]["action"] == "escalate"
