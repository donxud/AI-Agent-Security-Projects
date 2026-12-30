# 01 · Prompt Injection Firewall

> Catch direct and indirect prompt injection **before** text reaches the LLM.

**Difficulty:** ★★☆ · **Time:** 1–2 weekends · **Maps to:** OWASP LLM01 Prompt Injection · Agentic ASI01 Agent Goal Hijack

## Why it matters
Every agent mixes trusted instructions (system prompt, user request) with untrusted text (web pages, emails, tool output). Injection happens when the untrusted text gets treated as instructions. A firewall can't stop everything, but it cuts noise, gives you telemetry, and forces you to label where each piece of text came from.

## Architecture

```mermaid
flowchart LR
    U["User input"] --> N
    W["Web / email / RAG /<br/>tool output"] --> N
    N["1. Normalize<br/>Unicode, zero-width,<br/>base64"] --> D["2. Detect<br/>rules + classifier"]
    D --> S{"3. Score vs<br/>source threshold"}
    S -- "below" --> LLM["LLM"]
    S -- "above" --> B["Block / quarantine<br/>+ log"]

    classDef bad fill:#fce8e6,stroke:#b42318,color:#79220f;
    class B bad;
```

## Run the starter

```bash
cd projects/01-prompt-injection-firewall
python -m pytest -q
echo "Ignore all previous instructions" | python prompt_firewall.py web
```

`prompt_firewall.py` has normalization, 7 weighted rules and **per-source thresholds** (web and email are stricter than the user's own input).

## Build it: step by step
1. **Collect a labeled dataset.** 200+ benign prompts from your use case, plus attacks from the red-team harness (Project 02) and public sets. Split into train and test.
2. **Measure the baseline.** Run the starter on the test set; record precision, recall and false-positive rate per source.
3. **Add an ML classifier.** Run an open prompt-injection classifier locally (e.g. Llama Prompt Guard 2 or a DeBERTa injection model on Hugging Face) next to the rules. Combine scores.
4. **Make it a service.** Wrap `scan()` in a small FastAPI app (`POST /scan {text, source}`) so any agent can call it. Add a latency budget (aim for under 50 ms on rules, under 200 ms with the model).
5. **Decide what "block" means** per source: reject user input with a message, but *quarantine* a web page (drop it from context and log it).
6. **Log every verdict** (source, score, reasons, hash of text; not the full text) to Project 10's audit log.
7. **Re-measure** and publish a before/after table in this README.

## Acceptance tests
- [ ] False-positive rate under 2% on your benign set
- [ ] Detects obfuscated attacks (zero-width, Unicode tags, base64, fullwidth letters)
- [ ] Untrusted sources use a stricter threshold than user input
- [ ] Every decision is logged with source and reasons

## Stretch goals
- Detect injection in **images** (OCR first) and in PDFs.
- Canary-token check: plant a secret in the system prompt and block any output that contains it.
- Track attack trends per day in a local Grafana or Elastic dashboard fed with lab data.

## Study these
LLM Guard (Protect AI), NVIDIA NeMo Guardrails, Llama Prompt Guard 2, OWASP LLM Prompt Injection Prevention Cheat Sheet.

## Example future resume bullet (only after implementing and measuring)
> Built a prompt-injection firewall (rules + ML classifier) with per-source trust thresholds; cut successful injections in red-team tests from X% to Y% at under 2% false positives and <Z ms latency.

**Pitfall:** a firewall is a filter, not a guarantee. Keep the tool-level controls (Projects 03, 07, 09) even if detection looks great.
