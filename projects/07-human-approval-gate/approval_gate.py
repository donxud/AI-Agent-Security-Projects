"""Project 07 starter: human-in-the-loop approval for high-risk agent actions.

Key ideas:
  1. Risk rules decide which actions need a human (payments, deletes, external email...).
  2. The approver sees the EXACT action; approval is bound to a hash of the
     tool name + arguments, so the agent cannot swap arguments after approval.
  3. Approvals expire, are single-use, and the requester cannot approve itself.
  4. Every decision is logged (feed it into Project 10).
"""
from __future__ import annotations

import hashlib
import json
import secrets
import time
from dataclasses import dataclass, field


def action_hash(tool: str, args: dict) -> str:
    return hashlib.sha256(json.dumps({"tool": tool, "args": args}, sort_keys=True).encode()).hexdigest()


DEFAULT_RULES = [
    ("payment over limit", lambda t, a: t in {"transfer_funds", "refund", "pay_invoice"} and float(a.get("amount", 0)) > 100),
    ("destructive", lambda t, a: t.startswith(("delete_", "drop_", "purge_")) or a.get("recursive") is True),
    ("external email", lambda t, a: t == "send_email" and not str(a.get("to", "")).endswith("@example.org")),
    ("permission change", lambda t, a: t in {"grant_role", "add_admin", "change_mfa"}),
]


@dataclass
class Request:
    id: str
    requester: str
    tool: str
    args: dict
    reasons: list[str]
    digest: str
    created: float
    status: str = "pending"          # pending | approved | denied | used | expired
    approver: str | None = None
    note: str = ""


@dataclass
class ApprovalGate:
    rules: list = field(default_factory=lambda: list(DEFAULT_RULES))
    ttl_seconds: int = 900
    clock: object = time.time
    log: list = field(default_factory=list)
    requests: dict = field(default_factory=dict)

    def evaluate(self, requester: str, tool: str, args: dict) -> dict:
        reasons = [name for name, rule in self.rules if rule(tool, args)]
        if not reasons:
            self._log("auto_allow", requester, tool, args)
            return {"decision": "allow"}
        rid = secrets.token_urlsafe(8)
        self.requests[rid] = Request(rid, requester, tool, args, reasons, action_hash(tool, args), self.clock())
        self._log("approval_requested", requester, tool, args, rid=rid, reasons=reasons)
        return {"decision": "pending", "request_id": rid, "reasons": reasons}

    def decide(self, rid: str, approver: str, approve: bool, note: str = "") -> Request:
        req = self.requests[rid]
        if req.status != "pending":
            raise PermissionError(f"request is {req.status}")
        if approver == req.requester:
            raise PermissionError("requester cannot approve its own action")
        if self.clock() - req.created > self.ttl_seconds:
            req.status = "expired"
            raise PermissionError("request expired")
        req.status, req.approver, req.note = ("approved" if approve else "denied"), approver, note
        self._log(req.status, approver, req.tool, req.args, rid=rid, note=note)
        return req

    def execute(self, rid: str, tool: str, args: dict, run) -> object:
        """Only runs `run(tool, args)` if this exact action was approved and unused."""
        req = self.requests.get(rid)
        if not req or req.status != "approved":
            raise PermissionError("no valid approval")
        if self.clock() - req.created > self.ttl_seconds:
            req.status = "expired"
            self._log("expired", req.requester, req.tool, req.args, rid=rid)
            raise PermissionError("approval expired before execution")
        if action_hash(tool, args) != req.digest:
            self._log("tamper_blocked", req.requester, tool, args, rid=rid)
            raise PermissionError("action differs from what was approved")
        req.status = "used"
        self._log("executed", req.requester, tool, args, rid=rid)
        return run(tool, args)

    def _log(self, event, actor, tool, args, **extra):
        self.log.append({"ts": self.clock(), "event": event, "actor": actor, "tool": tool,
                         "args_hash": action_hash(tool, args), **extra})
