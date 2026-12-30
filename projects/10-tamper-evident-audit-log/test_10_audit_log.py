import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(__file__))
from audit_log import AuditLog  # noqa: E402

KEY = b"test-key-not-for-production"


def make(tmp_path, n=5):
    p = tmp_path / "audit.jsonl"
    log = AuditLog(str(p), KEY)
    for i in range(n):
        log.append("agent-1", "tool_call", "kb_search", {"q": f"q{i}"}, "allow")
    return p, log


def lines(p):
    return p.read_text().splitlines()


def test_clean_log_verifies(tmp_path):
    p, log = make(tmp_path)
    assert log.verify() == (True, [])


def test_edit_detected(tmp_path):
    p, log = make(tmp_path)
    ls = lines(p)
    rec = json.loads(ls[2]); rec["decision"] = "deny"; ls[2] = json.dumps(rec, sort_keys=True)
    p.write_text("\n".join(ls) + "\n")
    ok, problems = log.verify()
    assert not ok and any("MAC mismatch" in x for x in problems)


def test_deletion_detected(tmp_path):
    p, log = make(tmp_path)
    ls = lines(p); del ls[1]
    p.write_text("\n".join(ls) + "\n")
    ok, problems = log.verify()
    assert not ok and any("chain broken" in x for x in problems)


def test_reorder_detected(tmp_path):
    p, log = make(tmp_path)
    ls = lines(p); ls[1], ls[2] = ls[2], ls[1]
    p.write_text("\n".join(ls) + "\n")
    assert log.verify()[0] is False


def test_truncation_detected_with_anchor(tmp_path):
    p, log = make(tmp_path)
    anchor = log.anchor()                       # stored externally
    p.write_text("\n".join(lines(p)[:3]) + "\n")
    ok, _ = log.verify()
    assert ok and log.anchor()["seq"] < anchor["seq"]   # chain is valid but shorter: anchor reveals it


def test_reopen_refuses_tampered_log(tmp_path):
    p, _ = make(tmp_path)
    p.write_text(p.read_text().replace("kb_search", "kb_delete", 1))
    with pytest.raises(ValueError):
        AuditLog(str(p), KEY)


def test_reopen_continues_chain(tmp_path):
    p, _ = make(tmp_path, 3)
    log2 = AuditLog(str(p), KEY)
    log2.append("agent-1", "tool_call", "kb_search", {}, "allow")
    assert log2.verify() == (True, []) and log2.seq == 4
