# 10 · Tamper-Evident Audit Logger

> Record every tool call, argument and decision an agent makes, in a log where any change is detectable.

**Difficulty:** ★★☆ · **Time:** 1 weekend · **Maps to:** Agentic ASI10 Rogue Agents, ASI08 Cascading Failures (forensics) · EU AI Act Art. 12 record-keeping

## Why it matters
When an agent does something wrong, you need to know exactly what it did, why, and on whose behalf. A compromised agent host may also try to hide its tracks. A hash-chained log won't stop deletion, but it makes any edit, deletion, reordering or insertion **provable**.

## Architecture

```mermaid
flowchart LR
    E1["Entry 1<br/>data + prev=000…"] --> E2["Entry 2<br/>data + prev=MAC1"]
    E2 --> E3["Entry 3<br/>data + prev=MAC2"]
    E3 --> EN["…"]
    EN --> AN["Anchor (seq, head MAC)<br/>shipped every N minutes"]
    AN --> X["External store:<br/>SIEM / WORM bucket"]
```

Each entry's MAC covers its content **and** the previous MAC. Change one entry and every later link breaks.

## Run the starter

```bash
cd projects/10-tamper-evident-audit-log
python -m pytest -q
```

`audit_log.py` writes HMAC-chained JSON lines with sequence numbers and `fsync`, verifies the chain on open, pinpoints the broken line, and produces anchors for external storage.

## Build it: step by step
1. **Define the event schema:** time, agent ID, end-user ID, session, tool, arguments (redacted with Project 05), decision (allow/deny/approval), policy version, model version, result status.
2. **Hook every control point:** firewall verdicts (01), proxy decisions (03), approvals (07), breaker trips (13), sandbox runs (04).
3. **Protect the key.** Load the HMAC key from a secrets manager or KMS, not from disk next to the log.
4. **Anchor externally** every 5 minutes: send `anchor()` to your SIEM or a WORM bucket (e.g. S3 Object Lock in compliance mode). Truncation then shows up as a gap.
5. **Ship logs** to a local, disconnected Elastic or Splunk test instance and build a "verify chain" scheduled job that alerts on failure.
6. **Write a forensic query:** "show everything agent X did for user Y between T1 and T2."
7. **Set retention** that matches your regulatory needs, and test restore.

## Acceptance tests
- [ ] Edits, deletions, reordering and insertion are all detected and located
- [ ] Truncation detected by comparing with the last external anchor
- [ ] No secrets or raw PII in log entries
- [ ] Writing a log entry adds under 5 ms to a tool call

## Stretch goals
- Merkle tree with inclusion proofs (like Certificate Transparency) for efficient audits.
- Sign anchors with a key held by a separate team.
- Publish anchors to a transparency log such as Sigstore Rekor.

## Study these
RFC 9162 (Certificate Transparency v2), AWS S3 Object Lock / CloudTrail log file validation, Sigstore Rekor.

## Example future resume bullet (only after implementing and measuring)
> Built a tamper-evident, hash-chained audit log for all agent tool calls and policy decisions with external anchoring; detects any edit, deletion or truncation and supports full forensic replay.
