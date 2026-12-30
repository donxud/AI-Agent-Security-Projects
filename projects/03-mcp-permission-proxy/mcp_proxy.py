"""Project 03 starter: a least-privilege policy check for MCP `tools/call` requests.

Sits between the agent (MCP client) and MCP servers. Every JSON-RPC `tools/call`
is checked against a per-agent policy BEFORE it is forwarded:
  - tool must be explicitly allowed (default deny)
  - arguments must match constraints (regex, allowlist, max length, max value)
  - per-tool rate limits
  - risky tools return "needs_approval" (hand off to Project 07)

Wire it into a real proxy later (stdio or Streamable HTTP). This file is the
decision engine, which is the part worth testing hard.
"""
from __future__ import annotations

import fnmatch
import json
import re
import time
from collections import defaultdict, deque
from dataclasses import dataclass


@dataclass
class Decision:
    action: str          # allow | deny | needs_approval
    reason: str


class PolicyEngine:
    def __init__(self, policy: dict, clock=time.monotonic):
        self.policy = policy
        self.clock = clock
        self.calls: dict[tuple, deque] = defaultdict(deque)

    def check(self, agent_id: str, tool: str, args: dict) -> Decision:
        agent = self.policy.get("agents", {}).get(agent_id)
        if agent is None:
            return Decision("deny", f"unknown agent {agent_id}")
        rule = next((r for pat, r in agent.get("tools", {}).items() if fnmatch.fnmatchcase(tool, pat)), None)
        if rule is None:
            return Decision("deny", f"tool {tool} not in allowlist")

        for name, c in rule.get("args", {}).items():
            if c.get("required") and name not in args:
                return Decision("deny", f"missing required arg {name}")
            if name not in args:
                continue
            val = args[name]
            if "allow" in c and val not in c["allow"]:
                return Decision("deny", f"arg {name}={val!r} not in allowlist")
            if "pattern" in c and not re.fullmatch(c["pattern"], str(val)):
                return Decision("deny", f"arg {name} fails pattern")
            if "max_len" in c and len(str(val)) > c["max_len"]:
                return Decision("deny", f"arg {name} too long")
            if "max" in c and float(val) > c["max"]:
                return Decision("deny", f"arg {name} exceeds max {c['max']}")
        if rule.get("strict_args") and set(args) - set(rule.get("args", {})):
            return Decision("deny", f"unexpected args {sorted(set(args) - set(rule['args']))}")

        limit = rule.get("rate_per_min")
        if limit:
            q, now = self.calls[(agent_id, tool)], self.clock()
            while q and now - q[0] > 60:
                q.popleft()
            if len(q) >= limit:
                return Decision("deny", "rate limit exceeded")
            q.append(now)

        if rule.get("approval"):
            return Decision("needs_approval", "tool marked high-risk")
        return Decision("allow", "policy match")

    def handle_jsonrpc(self, agent_id: str, raw: str) -> dict:
        """Inspect one JSON-RPC message; return either the message to forward or an error."""
        msg = json.loads(raw)
        if msg.get("method") != "tools/call":
            return {"forward": msg}
        p = msg.get("params", {})
        d = self.check(agent_id, p.get("name", ""), p.get("arguments", {}) or {})
        if d.action == "allow":
            return {"forward": msg}
        return {"response": {"jsonrpc": "2.0", "id": msg.get("id"),
                             "error": {"code": -32001, "message": f"blocked by policy: {d.action}: {d.reason}"}}}


EXAMPLE_POLICY = {
    "agents": {
        "support-bot": {
            "tools": {
                "kb_search": {"args": {"query": {"required": True, "max_len": 200}}, "rate_per_min": 30},
                "ticket_*": {"args": {"ticket_id": {"pattern": r"TCK-\d{6}"}}},
                "send_email": {"args": {"to": {"pattern": r"[^@\s]+@example\.org"}}, "approval": True},
                "refund": {"args": {"amount": {"required": True, "max": 100}}, "approval": True, "strict_args": True},
            }
        }
    }
}
