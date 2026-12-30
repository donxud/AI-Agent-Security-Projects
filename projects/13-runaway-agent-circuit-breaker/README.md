# 13 · Runaway-Agent Circuit Breaker

> Automatically stop infinite loops, oscillation and token-burn attacks.

**Difficulty:** ★★☆ · **Time:** 1 weekend · **Maps to:** OWASP LLM06 Unbounded Consumption · Agentic ASI08 Cascading Failures, ASI10 Rogue Agents

## Why it matters
Agents loop. A bad tool response, a confusing page or a deliberate "denial of wallet" prompt can make an agent call the same tool forever or generate huge outputs, costing money and hammering downstream systems. A breaker caps the damage and gives a human the reset button.

## Architecture

```mermaid
stateDiagram-v2
    [*] --> Closed
    Closed --> Closed: step within budget
    Closed --> Open: steps / tokens / cost / time exceeded
    Closed --> Open: same call repeated N times
    Closed --> Open: A-B-A-B oscillation
    Closed --> Open: consecutive errors / burn-rate spike
    Open --> Open: all calls rejected
    Open --> Closed: human reset (logged)
```

## Run the starter

```bash
cd projects/13-runaway-agent-circuit-breaker
python -m pytest -q
```

`circuit_breaker.py` tracks steps, tokens, cost, wall time, repeated identical calls, two-call oscillation, consecutive errors and tokens-per-minute. Once tripped it stays open until `reset(approver)`.

## Build it: step by step
1. **Wrap your agent loop:** call `record_llm()` after every model call (use the provider's usage numbers) and `record_tool()` after every tool call.
2. **Set budgets per task type** (a quick lookup vs a research job) from real usage: p95 × 2 is a reasonable start.
3. **Add global limits** too: per user per day, per agent per hour, and per organization, stored in Redis so they survive restarts and multiple workers.
4. **Detect semantic loops:** near-identical calls (same tool, args differ only by a page number or timestamp) using normalized signatures.
5. **Degrade gracefully:** on trip, return a clear message to the user and save the transcript for review.
6. **Alert** on trips (SIEM or chat), with the reason and the last 10 calls; log to Project 10.
7. **Attack it:** prompts that ask for "repeat this 10,000 times", tools that always error, and pages that link to themselves.

## Acceptance tests
- [ ] Each trip condition triggers and reports a clear reason
- [ ] Tripped tasks stay blocked until a logged human reset
- [ ] Normal tasks never trip (measure on a sample of real runs)
- [ ] Limits are shared correctly across multiple worker processes

## Stretch goals
- Half-open state: allow one probe call after a cool-down.
- Anomaly detection on cost per task versus a per-agent baseline.
- Kill switch: one API call that stops every agent in an emergency.

## Study these
Circuit breaker pattern (Michael Nygard, *Release It!*), provider usage and rate-limit headers, OWASP LLM Unbounded Consumption.

## Example future resume bullet (only after implementing and measuring)
> Built a circuit breaker for LLM agents covering step, token, cost and time budgets, loop and oscillation detection and burn-rate limits; capped worst-case cost per task at $X and stopped all looping test scenarios within N steps.
