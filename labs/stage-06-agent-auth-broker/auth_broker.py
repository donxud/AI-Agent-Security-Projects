"""Stage 6 lab: a time-limited authorization broker for agents.

Agents should never hold a user's long-lived credentials. Instead:
  1. The user (or their session) grants the agent a TASK with a scope ceiling.
  2. For each tool call the agent asks the broker for a token that is
       - down-scoped   : only the scopes this call needs (subset of the grant)
       - audience-bound: valid for one resource server only
       - short-lived   : minutes, not days
       - single-use    : unique jti, replay rejected
       - delegated     : carries both the user (sub) and the agent (act claim),
                         in the spirit of OAuth 2.0 Token Exchange (RFC 8693)
  3. Resource servers verify the token and the scope on every request.
  4. Revoking the task revokes everything issued under it.

Tokens here are compact HS256 JWTs built with the stdlib so you can read every
step. In production use a vetted library (PyJWT/Authlib), asymmetric keys
(EdDSA/ES256) and your IdP's token-exchange endpoint.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
from dataclasses import dataclass, field


def _b64(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def _unb64(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def sign(claims: dict, key: bytes) -> str:
    head = _b64(json.dumps({"alg": "HS256", "typ": "JWT"}).encode())
    body = _b64(json.dumps(claims, separators=(",", ":")).encode())
    sig = _b64(hmac.new(key, f"{head}.{body}".encode(), hashlib.sha256).digest())
    return f"{head}.{body}.{sig}"


def decode(token: str, key: bytes) -> dict:
    try:
        head, body, sig = token.split(".")
    except ValueError:
        raise PermissionError("malformed token")
    if json.loads(_unb64(head)).get("alg") != "HS256":           # never trust alg from the token
        raise PermissionError("unexpected alg")
    expected = _b64(hmac.new(key, f"{head}.{body}".encode(), hashlib.sha256).digest())
    if not hmac.compare_digest(sig, expected):
        raise PermissionError("bad signature")
    return json.loads(_unb64(body))


@dataclass
class Grant:
    task_id: str
    user: str
    agent: str
    scopes: set[str]
    expires: float
    revoked: bool = False


@dataclass
class Broker:
    key: bytes
    issuer: str = "https://broker.example"
    max_token_ttl: int = 300
    clock: object = time.time
    grants: dict = field(default_factory=dict)
    used_jti: set = field(default_factory=set)

    def create_grant(self, user: str, agent: str, scopes: set[str], ttl: int = 3600) -> Grant:
        g = Grant(secrets.token_hex(8), user, agent, set(scopes), self.clock() + ttl)
        self.grants[g.task_id] = g
        return g

    def issue(self, task_id: str, agent: str, scopes: set[str], audience: str, ttl: int = 120) -> str:
        g = self.grants.get(task_id)
        if not g or g.revoked or self.clock() > g.expires:
            raise PermissionError("no active grant")
        if agent != g.agent:
            raise PermissionError("grant belongs to a different agent")
        if not scopes or not scopes <= g.scopes:
            raise PermissionError(f"scopes exceed grant: {sorted(scopes - g.scopes)}")
        now = self.clock()
        claims = {"iss": self.issuer, "sub": g.user, "act": {"sub": agent}, "aud": audience,
                  "scope": " ".join(sorted(scopes)), "task": task_id, "jti": secrets.token_hex(12),
                  "iat": int(now), "exp": int(now + min(ttl, self.max_token_ttl))}
        return sign(claims, self.key)

    def revoke(self, task_id: str):
        self.grants[task_id].revoked = True

    # --- what a resource server does (often a separate service with the public key) ---
    def verify(self, token: str, audience: str, required_scope: str) -> dict:
        c = decode(token, self.key)
        if c.get("iss") != self.issuer:
            raise PermissionError("wrong issuer")
        if c.get("aud") != audience:
            raise PermissionError("wrong audience")
        if self.clock() >= c.get("exp", 0):
            raise PermissionError("expired")
        g = self.grants.get(c.get("task"))
        if not g or g.revoked:
            raise PermissionError("grant revoked")
        if required_scope not in c.get("scope", "").split():
            raise PermissionError("insufficient scope")
        if c["jti"] in self.used_jti:
            raise PermissionError("token replayed")
        self.used_jti.add(c["jti"])
        return c
