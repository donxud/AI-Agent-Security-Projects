"""Project 10 starter: a tamper-evident, append-only audit log for agent actions.

Each JSON line holds: seq, timestamp, event data, the previous entry's hash, and
an HMAC over all of it. Editing, deleting, reordering or inserting any line
breaks the chain and `verify()` reports exactly where.

Tamper-EVIDENT, not tamper-PROOF: someone with the key and write access can
rebuild the chain. Close that gap by periodically shipping the latest hash
("anchor") somewhere the agent host can't change: your SIEM, a WORM bucket
(e.g. S3 Object Lock), or a separate log server.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import time

GENESIS = "0" * 64


class AuditLog:
    def __init__(self, path: str, key: bytes, clock=time.time):
        self.path, self.key, self.clock = path, key, clock
        self.seq, self.last = 0, GENESIS
        if os.path.exists(path):
            ok, problems = self.verify()
            if not ok:
                raise ValueError(f"existing log failed verification: {problems[:3]}")

    def _mac(self, body: dict) -> str:
        return hmac.new(self.key, json.dumps(body, sort_keys=True, separators=(",", ":")).encode(), hashlib.sha256).hexdigest()

    def append(self, actor: str, action: str, tool: str | None = None, args: dict | None = None,
               decision: str | None = None, **extra) -> str:
        body = {"seq": self.seq + 1, "ts": self.clock(), "actor": actor, "action": action, "tool": tool,
                "args": args or {}, "decision": decision, "extra": extra, "prev": self.last}
        mac = self._mac(body)
        with open(self.path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps({**body, "mac": mac}, sort_keys=True) + "\n")
            fh.flush()
            os.fsync(fh.fileno())
        self.seq, self.last = body["seq"], mac
        return mac

    def verify(self) -> tuple[bool, list[str]]:
        problems, prev, expected_seq = [], GENESIS, 1
        with open(self.path, encoding="utf-8") as fh:
            for lineno, line in enumerate(fh, 1):
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError:
                    problems.append(f"line {lineno}: not valid JSON")
                    continue
                mac = rec.pop("mac", "")
                if not hmac.compare_digest(mac, self._mac(rec)):
                    problems.append(f"line {lineno}: MAC mismatch (edited)")
                if rec.get("prev") != prev:
                    problems.append(f"line {lineno}: chain broken (deleted/reordered/inserted)")
                if rec.get("seq") != expected_seq:
                    problems.append(f"line {lineno}: expected seq {expected_seq}, got {rec.get('seq')}")
                prev, expected_seq = mac, (rec.get("seq") or expected_seq) + 1
        self.seq, self.last = expected_seq - 1, prev
        return (not problems), problems

    def anchor(self) -> dict:
        """Ship this to an external system on a schedule; compare later to detect truncation."""
        return {"seq": self.seq, "head": self.last, "ts": self.clock()}
