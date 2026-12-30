# Stage 7 Lab · Strict Output Validation Layer

> Never act on model output until it passes schema and business-rule checks.

> Self-study only: offline, synthetic data, your own isolated machine. See [DISCLAIMER](../../DISCLAIMER.md).

**Learn:** schema validation (Pydantic, JSON Schema), grammar-constrained (CFG) decoding, NVIDIA NeMo Guardrails, retry-with-feedback, safe fallbacks. Pairs with Project 12 (SQL and shell verification).

```mermaid
flowchart TD
    M["Model output"] --> X{"Exactly one<br/>JSON object?"}
    X -- No --> RT["Retry with short error"]
    X -- Yes --> S{"Strict schema<br/>types, enums, ranges,<br/>no extra fields"}
    S -- No --> RT
    S -- Yes --> B{"Business rules<br/>amount ≤ total,<br/>approval limits"}
    B -- No --> RT
    B -- Yes --> A["Act on decision"]
    RT -- "retries left" --> M
    RT -- "out of retries" --> F["Safe fallback:<br/>escalate to human"]

    classDef ok fill:#e7f6ec,stroke:#1e7b3a,color:#0f4020;
    class A,F ok;
```

## Run

```bash
pip install "pydantic>=2"
cd labs/stage-07-output-schema-guard
python -m pytest -q
```

## Practice
1. **Use structured outputs:** a provider's JSON Schema mode on your own account with synthetic prompts, or, for local models, constrained decoding with Outlines, XGrammar or llguidance. Measure how often step 2 fails with and without it.
2. **Write business rules with the business owner.** Schema ≠ policy.
3. **Add NeMo Guardrails** output rails (topic, PII, fact-checking) and compare with your own checks.
4. **Fuzz the guard:** generate thousands of malformed and adversarial outputs (wrong types, Unicode tricks, huge strings, nested objects).
5. **Monitor** validation failure rate per model version; a spike means a model change or an attack.

## Done when
- [ ] No action is ever taken on unvalidated output
- [ ] Every failure path ends in a safe fallback
- [ ] Failure rate tracked with and without constrained decoding

## Read
Pydantic v2 docs, OpenAI/Anthropic structured-output docs, Outlines, XGrammar, NVIDIA NeMo Guardrails.
