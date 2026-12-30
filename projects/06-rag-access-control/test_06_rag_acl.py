import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from rag_acl import Doc, SecureRetriever, User  # noqa: E402

DOCS = [
    Doc("pub-1", "Holiday schedule for all staff", "acme", classification="public"),
    Doc("hr-1", "Salary bands and holiday payout policy", "acme", {"hr"}, classification="confidential"),
    Doc("eng-1", "Holiday on-call rotation for engineering", "acme", {"eng"}),
    Doc("ceo-1", "Board memo about holiday bonus", "acme", allowed_users={"ceo"}, classification="restricted"),
    Doc("other-1", "Holiday plan for another customer", "globex", {"eng"}, classification="public"),
]


def test_tenant_boundary_is_absolute():
    eng = User("alice", "acme", {"eng"})
    ids = {d.id for d in SecureRetriever(DOCS).retrieve("holiday plan", eng, k=10)}
    assert "other-1" not in ids


def test_group_and_clearance_enforced():
    eng = User("alice", "acme", {"eng"})
    ids = {d.id for d in SecureRetriever(DOCS).retrieve("holiday", eng, k=10)}
    assert ids == {"pub-1", "eng-1"}


def test_hr_needs_clearance_too():
    hr_low = User("bob", "acme", {"hr"}, clearance="internal")
    hr_ok = User("carol", "acme", {"hr"}, clearance="confidential")
    assert "hr-1" not in {d.id for d in SecureRetriever(DOCS).retrieve("salary", hr_low)}
    assert "hr-1" in {d.id for d in SecureRetriever(DOCS).retrieve("salary", hr_ok)}


def test_restricted_doc_only_for_named_user():
    ceo = User("ceo", "acme", set(), clearance="restricted")
    assert "ceo-1" in {d.id for d in SecureRetriever(DOCS).retrieve("board bonus", ceo)}


def test_audit_records_filtering():
    audit = []
    SecureRetriever(DOCS, audit).retrieve("holiday", User("alice", "acme", {"eng"}))
    assert audit[0]["filtered_out"] == 3 and audit[0]["user"] == "alice"


def test_context_marks_documents_as_data():
    ctx = SecureRetriever(DOCS).build_context("holiday", User("alice", "acme", {"eng"}))
    assert "trust='retrieved'" in ctx and "Salary" not in ctx
