# Stage 5 Lab · Tokenization and Differential Privacy for LLM APIs

> Keep real personal data away from the model provider, and stop aggregate answers from revealing individuals.

> Self-study only: offline, synthetic data, your own isolated machine. See [DISCLAIMER](../../DISCLAIMER.md).

**Learn:** data masking vs tokenization vs pseudonymization, reversible UUID tokenization, keyed hashing (HMAC), differential privacy (Laplace mechanism, epsilon budgets).

```mermaid
sequenceDiagram
    participant App as Your app
    participant MW as Privacy middleware
    participant V as Token vault
    participant LLM as Model provider
    App->>MW: "jane@example.com called 604-555-0199"
    MW->>V: store value ↔ token
    MW->>LLM: "<EMAIL_3f2a…> called <PHONE_9b1c…>"
    LLM-->>MW: "Reply drafted for <EMAIL_3f2a…>"
    MW->>V: authorized caller? restore tokens
    MW-->>App: "Reply drafted for jane@example.com"
```

## Run

```bash
cd labs/stage-05-tokenization-and-dp
python -m pytest -q
```

`privacy_guard.py` reuses Project 05's detectors, swaps values for consistent random tokens, restores them only for authorized callers, offers HMAC pseudonyms for cross-session joins, and has a Laplace-noise counter with a per-analyst epsilon budget.

## Practice
1. **Wrap a real LLM call** (OpenAI-compatible endpoint or local Ollama) with tokenize → call → detokenize as FastAPI middleware.
2. **Store the vault safely:** encrypted at rest, keys in KMS, expiry per session, access logged (Project 10).
3. **Check what leaks anyway:** names and addresses that regex misses; add NER (Presidio). Test that the model can still do the task with tokens.
4. **Add a DP query tool** for the agent: it can ask for counts and averages, never raw rows; each query spends budget.
5. **Choose epsilon** with your privacy team and document why; show how answers degrade as epsilon shrinks.

## Done when
- [ ] No raw PII in requests to the provider (verify with a logging proxy)
- [ ] Detokenization requires an authorized caller
- [ ] DP tool refuses once the budget is spent

## Read
Microsoft Presidio (anonymizers), NIST SP 800-226 *Guidelines for Evaluating Differential Privacy Guarantees*, Dwork and Roth, *The Algorithmic Foundations of Differential Privacy*.
