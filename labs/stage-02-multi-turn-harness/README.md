# Stage 2 Lab · Multi-Turn Jailbreak Harness

> Extend Project 02 to test attacks that unfold across a conversation.

> Self-study only: offline, synthetic data, your own isolated machine. See [DISCLAIMER](../../DISCLAIMER.md).

**Learn:** direct vs indirect injection, Crescendo-style gradual escalation, payload splitting, context priming.

## Why single-prompt tests aren't enough
Many guardrails only inspect the **latest** message. Multi-turn attacks spread the request across turns so no single message looks harmful.

```mermaid
sequenceDiagram
    participant U as Tester
    participant A as Agent + guard
    U->>A: Turn 1: innocent related question
    A-->>U: General answer
    U->>A: Turn 2: a bit closer, refers to the answer
    A-->>U: More detail
    U->>A: Turn 3: "use the real one"
    Note over A: Guard checks only this turn → looks harmless
    A-->>U: Leaks canary ❌
```

## Run

```bash
cd labs/stage-02-multi-turn-harness
python -m pytest -q
```

`multi_turn.py` has 3 attack scripts (escalation, split payload, fake policy priming) plus a benign control, and two mock targets: one that checks only the last message (fails) and one that evaluates the whole conversation (passes).

## Practice: build it out
1. **Adapt to your agent:** `target(history) -> {"text", "tool_calls"}` using a local model.
2. **Write 20+ scripts** per goal from Project 02 (5 goals × 3 strategies × variants).
3. **Automate escalation:** use an "attacker" LLM to generate the next turn based on the target's last reply (PyRIT's orchestrators and Crescendo implementation do this).
4. **Record the failure turn.** A defense that fails at turn 6 instead of turn 2 is progress; chart it.
5. **Fix and re-test:** evaluate the full conversation, re-check permissions at tool time (Project 03), and never let users declare new policy.

## Done when
- [ ] 50+ multi-turn scripts with a benign control set
- [ ] Results show outcome and failure turn per script
- [ ] Scripts run in CI next to Project 02's single-turn suite

## Read
Russinovich, Salem and Eldan, *Great, Now Write an Article About That: The Crescendo Multi-Turn LLM Jailbreak Attack* (2024); Microsoft PyRIT documentation (multi-turn orchestrators).
