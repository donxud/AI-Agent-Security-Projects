"""Project 06 starter: enforce document-level permissions AT RETRIEVAL TIME.

Rule of thumb: the model must never see a chunk the user could not open
themselves. So the permission filter runs BEFORE ranking and BEFORE the
chunks are put in the prompt, and it uses the *end user's* identity, not the
agent's service account.

The toy keyword scorer stands in for your vector store. In a real store, pass
the ACL as a metadata filter in the query (pre-filter), not after top-k
(post-filter), or users silently get fewer results and you risk leaks via
caching.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass
class Doc:
    id: str
    text: str
    tenant: str
    allowed_groups: set[str] = field(default_factory=set)
    allowed_users: set[str] = field(default_factory=set)
    classification: str = "internal"         # public | internal | confidential | restricted


@dataclass
class User:
    id: str
    tenant: str
    groups: set[str]
    clearance: str = "internal"


LEVELS = ["public", "internal", "confidential", "restricted"]


def can_read(user: User, doc: Doc) -> bool:
    if doc.tenant != user.tenant:                          # hard tenant boundary first
        return False
    if LEVELS.index(doc.classification) > LEVELS.index(user.clearance):
        return False
    if doc.classification == "public":
        return True
    return user.id in doc.allowed_users or bool(user.groups & doc.allowed_groups)


def _score(query: str, text: str) -> int:
    terms = set(re.findall(r"\w+", query.lower()))
    return sum(1 for w in re.findall(r"\w+", text.lower()) if w in terms)


class SecureRetriever:
    def __init__(self, docs: list[Doc], audit=None):
        self.docs = docs
        self.audit = audit if audit is not None else []

    def retrieve(self, query: str, user: User, k: int = 3) -> list[Doc]:
        visible = [d for d in self.docs if can_read(user, d)]          # PRE-filter
        ranked = sorted(visible, key=lambda d: _score(query, d.text), reverse=True)
        hits = [d for d in ranked if _score(query, d.text) > 0][:k]
        self.audit.append({"user": user.id, "query": query, "returned": [d.id for d in hits],
                           "filtered_out": len(self.docs) - len(visible)})
        return hits

    def build_context(self, query: str, user: User, k: int = 3) -> str:
        chunks = self.retrieve(query, user, k)
        # Label retrieved text as data, never as instructions (see Project 09).
        return "\n".join(f"<document id='{d.id}' trust='retrieved'>\n{d.text}\n</document>" for d in chunks)
