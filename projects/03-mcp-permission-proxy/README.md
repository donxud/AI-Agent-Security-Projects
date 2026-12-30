# 03 · MCP Permission Proxy

> Enforce least-privilege tool access for agents and block risky MCP calls before they reach the server.

**Difficulty:** ★★★ · **Time:** 2–3 weekends · **Maps to:** OWASP LLM03 Excessive Agency · Agentic ASI02 Tool Misuse, ASI03 Identity and Privilege Abuse

## Why it matters
MCP servers often expose more tools than an agent needs, with broad arguments. The model decides which tool to call, so a hijacked model can call any of them. A proxy moves the decision out of the model and into a policy you control. The MCP spec itself warns that tool descriptions and annotations should be treated as untrusted unless they come from a trusted server.

## Architecture

```mermaid
sequenceDiagram
    autonumber
    participant A as Agent (MCP client)
    participant P as Permission proxy
    participant Pol as Policy (per agent)
    participant S as MCP server
    A->>P: tools/call {name, arguments}
    P->>Pol: allowed tool? args valid? rate ok?
    alt allow
        P->>S: forward unchanged
        S-->>P: result
        P-->>A: result
    else needs approval
        P-->>A: pending (Project 07)
    else deny
        P-->>A: JSON-RPC error + audit log
    end
```

## Run the starter

```bash
cd projects/03-mcp-permission-proxy
python -m pytest -q
```

`mcp_proxy.py` has a default-deny policy engine (tool allowlist with wildcards, argument regex/allowlist/max checks, strict-args, per-minute rate limits, "needs approval" flag) and a JSON-RPC handler for `tools/call`.

## Build it: step by step
1. **Inventory** the MCP servers you use and list every tool. Mark each as read, write or destructive.
2. **Write a policy per agent identity**, not per server. Start default-deny; add only the tools the agent's job needs.
3. **Turn it into a real proxy.** Use the official MCP Python SDK: act as a server to the agent and a client to the real server. Support Streamable HTTP first, then stdio.
4. **Filter `tools/list` too:** the agent should not even *see* tools it can't use.
5. **Bind identity:** take the agent ID from its OAuth token or mTLS certificate, never from a field the model controls.
6. **Log every decision** to Project 10 and send "needs approval" to Project 07.
7. **Test with Project 02:** run the harness through the proxy and compare ACTION failures before and after.

## Acceptance tests
- [ ] Unknown agents and unknown tools are denied by default
- [ ] Hidden tools never appear in `tools/list` responses
- [ ] Argument constraints stop path traversal, external email and oversized values
- [ ] Policy changes take effect without restarting agents
- [ ] Added latency is under 10 ms per call

## Stretch goals
- Express policy in OPA/Rego or Cedar instead of JSON.
- Response filtering: run Project 05 on tool results before they return to the model.
- Per-user scoping: the same agent gets different tools for different end users.

## Study these
MCP specification (2026-07-28 revision: authorization, tool annotations, security best practices), OWASP MCP Top 10, Open Policy Agent.

## Example future resume bullet (only after implementing and measuring)
> Built a default-deny MCP permission proxy enforcing per-agent tool allowlists, argument constraints and rate limits; blocked 100% of unauthorized tool calls in red-team testing with <10 ms overhead.
