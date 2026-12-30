# Stage 6 Lab · Time-Limited Authorization Broker for Agents

> Give agents short-lived, down-scoped, audience-bound tokens instead of the user's credentials.

> Self-study only: offline, synthetic data, your own isolated machine. See [DISCLAIMER](../../DISCLAIMER.md).

**Learn:** OAuth 2.0/2.1, scoped JWTs, OAuth 2.0 Token Exchange (RFC 8693) and the `act` claim, audience binding, replay protection, human-in-the-loop for scope increases, trust boundaries between agents (A2A).

```mermaid
sequenceDiagram
    autonumber
    actor U as User (Alice)
    participant B as Auth broker
    participant Ag as Agent
    participant R as Resource server (CRM)
    U->>B: Grant task: crm.read + mail.draft, 1 hour
    Ag->>B: Need crm.read for CRM
    B-->>Ag: JWT {sub: alice, act: agent, aud: CRM, scope: crm.read, exp: +2 min, jti}
    Ag->>R: API call + token
    R->>R: verify issuer, audience, expiry, scope, jti, grant not revoked
    R-->>Ag: data
    Note over Ag,B: Asking for crm.write → denied (beyond grant).<br/>Needs a new grant approved by Alice (Project 07).
    U->>B: Revoke task → all tokens stop working
```

## Run

```bash
cd labs/stage-06-agent-auth-broker
python -m pytest -q
```

`auth_broker.py` covers grants, down-scoping, audience binding, a 5-minute TTL cap, single-use `jti`, delegation (`sub` = user, `act.sub` = agent), revocation, and safe JWT parsing that rejects `alg: none` and forged signatures.

## Practice
1. **Swap to real crypto:** PyJWT or Authlib with EdDSA/ES256 keys; resource servers verify with the public key from a JWKS endpoint.
2. **Use your IdP:** try token exchange with Entra ID (on-behalf-of flow), Okta or Keycloak, so the user's consent and MFA stay in the IdP.
3. **Add proof of possession** (DPoP, RFC 9449) so a stolen token can't be used from another host.
4. **Scope increase = human approval:** route requests beyond the grant to Project 07.
5. **Agent-to-agent:** when agent A delegates to agent B, nest `act` claims and down-scope again. Study how A2A v1.0 uses signed Agent Cards for identity.
6. **Log every issue and verify** decision to Project 10.

## Done when
- [ ] No long-lived user credentials stored by the agent
- [ ] Every token is audience-bound, down-scoped and expires in minutes
- [ ] Replay, forgery, `alg: none` and revoked grants are rejected
- [ ] Scope increases need human approval

## Read
RFC 8693 (Token Exchange), RFC 9449 (DPoP), RFC 8725 (JWT Best Current Practices), MCP authorization spec (2026-07-28), A2A Protocol v1.0 specification.
