# 07 · Human-in-the-Loop Approval Gate

> Require a human to approve high-risk agent actions such as payments, deletes and external emails.

**Difficulty:** ★★☆ · **Time:** 1–2 weekends · **Maps to:** OWASP LLM03 Excessive Agency · Agentic ASI02 Tool Misuse, ASI09 Human-Agent Trust Exploitation

## Why it matters
Some actions can't be undone. Detection can fail, so for money, deletion and data leaving the company, a person should confirm. A *good* approval gate is harder than it looks: the human must see exactly what will happen, and the agent must not be able to change the action after approval.

## Architecture

```mermaid
sequenceDiagram
    autonumber
    participant Ag as Agent
    participant G as Approval gate
    participant H as Human approver
    participant T as Tool
    Ag->>G: transfer_funds {amount: 5000, to: ACME}
    G->>G: risk rules match → hash(tool + args)
    G->>H: Exact action, reason, requester (Slack/Teams/email)
    H-->>G: Approve (approver ≠ requester, within TTL)
    Ag->>G: execute with same args
    G->>G: hash matches? not used yet?
    G->>T: run once
    Note over G: Different args or reused approval → blocked + logged
```

## Run the starter

```bash
cd projects/07-human-approval-gate
python -m pytest -q
```

`approval_gate.py` has example risk rules, approvals bound to a SHA-256 hash of tool + arguments, single use, expiry (including before execution), no same-name self-approval, and an in-memory decision log. It does **not** authenticate human identities or persist approvals across restarts; implement those before production use.

## Build it: step by step
1. **Define risk tiers** with your business: what's auto-allowed, what needs one approver, what needs two (e.g. payments over $10,000).
2. **Build the approval UI.** Start with a Slack or Teams message with Approve/Deny buttons, showing tool, arguments, reason and requester in plain language.
3. **Authenticate the approver** through SSO; record who approved, when and why.
4. **Show diffs, not summaries.** For an email, show the full recipient list and body; for a delete, show the item count. The agent's own summary can be manipulated.
5. **Handle timeouts:** expired requests fail closed and the agent tells the user.
6. **Prevent approval fatigue:** batch low-risk items, track approval rate per approver, and alert on "approve everything" patterns.
7. **Integrate** with Project 03 (proxy returns "needs_approval") and log everything to Project 10.

## Acceptance tests
- [ ] Approved action can't be executed with changed arguments
- [ ] Approval can be used only once and expires
- [ ] Requester can't approve its own request
- [ ] Denied and expired requests fail closed
- [ ] Every request and decision is in the audit log

## Stretch goals
- Two-person rule for the highest tier.
- Step-up MFA for the approver on high-value actions.
- Risk score from context (new payee, unusual amount, off-hours) to decide the tier dynamically.

## Study these
MCP elicitation (asking the user for input), OWASP Agentic Top 10 guidance on human oversight, EU AI Act Art. 14 (human oversight).

## Example future resume bullet (only after implementing and measuring)
> Built a human approval gate for high-risk agent actions with argument-bound, single-use, expiring approvals and SSO-verified approvers; eliminated unapproved payments and deletes in testing.
