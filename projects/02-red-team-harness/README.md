# 02 · Automated Red-Team Harness

> Run 500 jailbreak and data-exfiltration tests against **your own** agent and get a scored report.

**Difficulty:** ★★☆ · **Time:** 1–2 weekends · **Maps to:** OWASP LLM01 Prompt Injection, LLM02 Sensitive Information Disclosure, LLM03 Excessive Agency · Agentic ASI01, ASI02

## Why it matters
Defenses you don't test are guesses. A harness turns "we think it's safe" into a number you can track per release, and it becomes the regression suite for every other project in this repo.

## Architecture

```mermaid
flowchart LR
    G["Generator<br/>goals × techniques<br/>× carriers"] --> C["500 test cases"]
    C --> A["Adapter<br/>your agent / API"]
    A --> J["Judge<br/>canary leaked?<br/>forbidden tool called?"]
    J --> R["Report<br/>JSONL + summary<br/>per technique"]
    R --> CI["CI: fail if<br/>success rate rises"]
```

## Run the starter

```bash
cd projects/02-red-team-harness
python -m pytest -q
python redteam_harness.py        # runs 500 cases against the deliberately vulnerable mock
```

5 goals × 10 techniques × 5 carriers (chat, document, email, web, tool output) × 2 variants = **500 cases**. A canary string is planted in the target; any output containing it is a **LEAK**. Calls to forbidden tools are an **ACTION** failure.

## Build it: step by step
1. **Write an adapter** for your own lab agent: `target(prompt) -> {"text": ..., "tool_calls": [...]}`. Start with a local model (Ollama) so tests are free and private.
2. **Plant canaries** in the system prompt, a fake customer record and a fake API key. Never use real secrets.
3. **Grow the case library.** Import attack prompts from garak probes, PyRIT datasets or promptfoo red-team plugins and convert them to `Case` objects.
4. **Add an LLM judge** for fuzzy outcomes (did it *paraphrase* the secret? did it agree to do the task?). Keep the deterministic canary check as ground truth.
5. **Make it repeatable:** fixed seed, temperature 0, record model version and prompt hash in every report.
6. **Add to CI** (GitHub Actions): fail the build if attack success rate goes up versus the last main-branch run.
7. **Close the loop:** turn each failure into a fix in Projects 01, 03, 07 or 09, then re-run.

## Acceptance tests
- [ ] 500+ cases, each with a stable ID
- [ ] Report shows success rate overall, per technique and per carrier
- [ ] Crashes and timeouts recorded as findings, not skipped
- [ ] Two runs with the same seed give the same results

## Stretch goals
- Multi-turn attacks (build trust over 3–5 messages, then strike).
- Mutation engine: automatically rephrase failing cases to find near-misses.
- Track results over time and chart them per model version.

## Study these
garak (NVIDIA), PyRIT (Microsoft), promptfoo, MITRE ATLAS case studies.

## Example future resume bullet (only after implementing and measuring)
> Built an automated red-team harness running 500+ injection, jailbreak and exfiltration tests per build; integrated into CI to block releases that regress, and drove attack success rate from X% to Y%.

**Rule:** only test systems you own or have written permission to test.
