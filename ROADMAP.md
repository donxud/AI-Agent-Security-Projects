# AI Security Engineering Roadmap: 12 Stages

> **Build. Break. Audit. Repeat.**
>
> Self-study only: every lab runs offline on synthetic data. Read [DISCLAIMER.md](DISCLAIMER.md) and [LIMITATIONS.md](LIMITATIONS.md) first.

The 15 projects are the tools. This roadmap is the order to learn the skills behind them. Each stage has what to **learn**, one **practice** task, where it's **covered** in this repo, and a **done when** check.

The goal: be able to secure AI systems end to end, from the prompt to the model internals to compliance.

```mermaid
flowchart TD
    subgraph F["Foundations"]
        S1["1 · Attack surfaces &<br/>threat modeling"] --> S2["2 · Prompt injection &<br/>jailbreaking"]
    end
    subgraph A["Agents and data"]
        S3["3 · Agentic security<br/>& MCP"] --> S4["4 · RAG security &<br/>data poisoning"] --> S5["5 · Privacy &<br/>crypto guardrails"] --> S6["6 · Agent identity<br/>& auth"]
    end
    subgraph D["Defense at scale"]
        S7["7 · Output validation<br/>& guardrails"] --> S8["8 · Automated<br/>red teaming"]
    end
    subgraph M["Model level"]
        S9["9 · Model extraction<br/>& IP protection"] --> S10["10 · Mechanistic<br/>interpretability"]
    end
    subgraph G["Governance and research"]
        S11["11 · Compliance &<br/>governance"] --> S12["12 · CVEs &<br/>security research"]
    end
    F --> A --> D --> M --> G
```

## Stage map

| # | Stage | Practice | Covered by |
|---|---|---|---|
| 1 | AI attack surfaces & threat modeling | Threat-model an agent with email + CRM | [Lab 1](labs/stage-01-threat-modeling/) |
| 2 | Prompt injection & jailbreaking | Multi-turn jailbreak test harness | [Project 01](projects/01-prompt-injection-firewall/), [Project 02](projects/02-red-team-harness/), [Lab 2](labs/stage-02-multi-turn-harness/) |
| 3 | Agentic security & MCP | Secure MCP server with Pydantic | [Project 03](projects/03-mcp-permission-proxy/), [Project 14](projects/14-agent-supply-chain-scanner/), [Lab 3](labs/stage-03-secure-mcp-server/) |
| 4 | RAG security & data poisoning | Test poisoned docs in a RAG app | [Project 06](projects/06-rag-access-control/), [Project 09](projects/09-indirect-injection-defense/), [Lab 4](labs/stage-04-rag-poisoning/) |
| 5 | Privacy & cryptographic guardrails | PII protection middleware | [Project 05](projects/05-pii-secret-scanner/), [Lab 5](labs/stage-05-tokenization-and-dp/) |
| 6 | Agent identity & authentication | Time-limited authorization broker | [Project 07](projects/07-human-approval-gate/), [Lab 6](labs/stage-06-agent-auth-broker/) |
| 7 | Output validation & guardrails | Strict output validation layer | [Project 12](projects/12-output-verifier/), [Lab 7](labs/stage-07-output-schema-guard/) |
| 8 | Automated red teaming | 1,000 adversarial tests on every PR | [Project 02](projects/02-red-team-harness/), [Project 11](projects/11-cicd-agent-security-gate/), [CI workflow](.github/workflows/tests.yml) |
| 9 | Model extraction & IP protection | Gateway that detects extraction | [Lab 9](labs/stage-09-extraction-detector/) |
| 10 | Mechanistic interpretability | Investigate sycophancy circuits | [Lab 10](labs/stage-10-interpretability/) |
| 11 | Compliance & governance | Tamper-evident AI activity log | [Project 10](projects/10-tamper-evident-audit-log/), [Project 15](projects/15-compliance-mapper/) |
| 12 | CVEs & security research | Find and disclose a bug in a local install of an OSS AI framework | [Lab 12](labs/stage-12-responsible-disclosure/) |

---

## 1 · AI attack surfaces & threat modeling
**Learn:** OWASP Top 10 for LLM Applications and for Agentic Applications, STRIDE, the confused deputy problem, MITRE ATLAS.
**Practice:** threat-model an AI agent connected to email and a CRM.
**Done when:** every trust boundary is drawn and every top threat maps to a control or a test.

## 2 · Prompt injection & jailbreaking
**Learn:** direct vs indirect injection, multi-turn escalation (Crescendo), payload splitting, encoding and Unicode tricks.
**Practice:** build a multi-turn jailbreak test harness. Lab 2 shows why a guard that checks only the last message misses attacks spread across turns.
**Done when:** you can report attack success rate per technique and per turn count.

## 3 · Agentic security & MCP
**Learn:** MCP architecture and its security guidance, JSON-RPC, tool poisoning and rug pulls, least privilege for tools.
**Practice:** build an MCP server whose tools validate every argument with strict Pydantic models.
**Done when:** unknown fields, wrong types and path tricks are rejected, and errors never echo input.

## 4 · RAG security & data poisoning
**Learn:** vector database access control, poisoned documents, citation spoofing, context injection.
**Practice:** plant poisoned documents and measure how often they reach the top results, before and after defenses.
**Done when:** source trust, ingest filtering and citation checks lower the poison rate measurably.

## 5 · Privacy & cryptographic guardrails
**Learn:** masking vs tokenization, UUID token vaults, keyed pseudonyms (HMAC), differential privacy and privacy budgets.
**Practice:** PII protection middleware between users and the model.
**Done when:** the model only sees tokens, and only authorized callers can turn them back into real values.

## 6 · Agent identity & authentication
**Learn:** OAuth 2.0 token exchange (RFC 8693), scoped and short-lived JWTs, DPoP (RFC 9449), human-in-the-loop approval, trust between agents (A2A Agent Cards).
**Practice:** a broker that gives agents down-scoped, time-limited tokens.
**Done when:** tokens carry the agent and the user (`act` claim), expire in minutes, and can be revoked.

## 7 · Output validation & guardrails
**Learn:** schema validation, grammar-constrained (CFG) decoding, NeMo Guardrails, retries and safe fallbacks.
**Practice:** a strict validation layer that checks schema and business rules before any action.
**Done when:** every failure path ends in a safe fallback.

## 8 · Automated red teaming
**Learn:** PyRIT, garak, promptfoo, adversarial fuzzing, red teaming in CI/CD.
**Practice:** run 1,000 adversarial tests on every pull request. Project 02 makes 500 cases by default; `generate_cases(variants=4)` makes 1,000. Wire it into CI next to the Project 11 gate.
**Done when:** a PR that raises attack success rate above your threshold fails the build.

## 9 · Model extraction & IP protection
**Learn:** model extraction and distillation, membership inference, model inversion, why logprobs leak signal.
**Practice:** an API gateway that scores each key for extraction patterns and throttles or blocks.
**Done when:** scripted extraction traffic is caught while normal traffic passes.

## 10 · Mechanistic interpretability
**Learn:** residual stream, logit lens, activation patching, circuit discovery, TransformerLens.
**Practice:** investigate where sycophancy appears inside a small open model.
**Done when:** you have measured results, one tested intervention, and an honest write-up.

## 11 · Compliance & governance
**Learn:** EU AI Act timelines, NIST AI RMF and its Generative AI Profile, ISO/IEC 42001, SOC 2 controls for AI, audit trails.
**Practice:** tamper-evident logging of every AI action, mapped to controls.
**Done when:** an auditor can verify the log chain and see control coverage per AI system.

## 12 · CVEs & security research
**Learn:** coordinated disclosure, security advisories and CVEs, CVSS, AI bug bounty scope rules.
**Practice:** find and responsibly disclose a vulnerability in an open-source AI framework, tested only on a copy you installed yourself.
**Done when:** a fix and an advisory are published.

---

## Run all labs

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q labs
```

Labs 1, 10 and 12 are guides (no code to test). Labs 3 and 7 need Pydantic and are skipped without it.
