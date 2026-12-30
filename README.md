# AI Agent Security Engineering: 15 Hands-On Projects

**Self-study portfolio · Prompt injection · MCP · Sandboxing · RAG security · Red teaming · Detection · Governance**

> **SELF-STUDY ONLY — NOT FOR PRODUCTION DEPLOYMENT.** This repository contains 15 experimental Python learning prototypes and guided exercises. It is not a security product, professional security assessment, deployed system, or evidence of real-world protection. Use only synthetic data in isolated, personally controlled environments. Do not connect these examples to production systems, real accounts, enterprise networks, external targets, or privileged tools. Tests verify narrow educational behavior only and provide no security or compliance assurance.
>
> Read [DISCLAIMER.md](DISCLAIMER.md) and [LIMITATIONS.md](LIMITATIONS.md) before using any code. Personal project; not affiliated with any employer. [MIT License](LICENSE).

[![tests](https://img.shields.io/badge/tests-144%20passing-brightgreen)](#quick-start) ![python](https://img.shields.io/badge/python-3.10%2B-blue) ![deps](https://img.shields.io/badge/runtime%20deps-stdlib%20%2B%20pydantic-lightgrey) ![license](https://img.shields.io/badge/license-MIT-blue) ![scope](https://img.shields.io/badge/scope-self--study%20only-orange)

## Where each project fits

Every project protects one point in a typical agent's path, from build time to runtime to governance.

```mermaid
flowchart LR
    subgraph BUILD["Build time"]
        P11["11 CI/CD gate"]
        P14["14 Supply-chain scan"]
    end
    subgraph INPUT["Input"]
        P01["01 Injection firewall"]
        P09["09 Indirect injection defense"]
        P05a["05 PII / secret scan"]
    end
    subgraph CORE["Agent + data"]
        LLM(("LLM agent"))
        P06["06 RAG access control"]
        P13["13 Circuit breaker"]
    end
    subgraph ACTION["Actions"]
        P03["03 MCP permission proxy"]
        P07["07 Approval gate"]
        P12["12 Output verifier"]
        P04["04 Sandbox"]
    end
    subgraph OVERSIGHT["Oversight"]
        P10["10 Audit log"]
        P08["08 Shadow AI detector"]
        P02["02 Red-team harness"]
        P15["15 Compliance mapper"]
    end
    BUILD --> INPUT --> CORE --> ACTION --> OVERSIGHT
```

## The 15 projects

| # | Project | What you build | Level | Maps to (OWASP) |
|---|---|---|---|---|
| 01 | [Prompt injection firewall](projects/01-prompt-injection-firewall/) | Normalize → detect → score by source → block | ★★☆ | LLM01 · ASI01 |
| 02 | [Red-team harness](projects/02-red-team-harness/) | 500 generated attacks, canary scoring, CI regression | ★★☆ | LLM01/02/03 · ASI01/02 |
| 03 | [MCP permission proxy](projects/03-mcp-permission-proxy/) | Default-deny tool policy, arg checks, rate limits | ★★★ | LLM03 · ASI02/03 |
| 04 | [Sandboxed code runner](projects/04-sandboxed-code-runner/) | rlimits + container/microVM, no network | ★★★ | LLM10 · ASI05 |
| 05 | [PII and secret scanner](projects/05-pii-secret-scanner/) | Two-way redaction with checksums and entropy | ★★☆ | LLM02 |
| 06 | [RAG access control](projects/06-rag-access-control/) | Tenant/clearance/group pre-filter at retrieval | ★★★ | LLM09/02 · ASI03 |
| 07 | [Human approval gate](projects/07-human-approval-gate/) | Argument-bound, single-use, expiring approvals | ★★☆ | LLM03 · ASI02/09 |
| 08 | [Shadow AI detector](projects/08-shadow-ai-detector/) | AI endpoint discovery from DNS/proxy/EDR logs | ★★☆ | LLM02 · governance |
| 09 | [Indirect injection defense](projects/09-indirect-injection-defense/) | Sanitize, spotlight, taint-gate sensitive tools | ★★★ | LLM01 · ASI01/06 |
| 10 | [Tamper-evident audit log](projects/10-tamper-evident-audit-log/) | HMAC hash chain + external anchors | ★★☆ | ASI08/10 · EU Art. 12 |
| 11 | [CI/CD security gate](projects/11-cicd-agent-security-gate/) | Fail PRs with unsafe tools or broad scopes | ★★☆ | LLM03/04 · ASI02/04 |
| 12 | [Output verifier](projects/12-output-verifier/) | SQL and shell checks + engine-level enforcement | ★★★ | LLM10 · ASI05 |
| 13 | [Runaway-agent circuit breaker](projects/13-runaway-agent-circuit-breaker/) | Budgets, loop/oscillation detection, burn rate | ★★☆ | LLM06 · ASI08/10 |
| 14 | [Supply-chain scanner](projects/14-agent-supply-chain-scanner/) | Vet MCP servers/skills, detect rug pulls | ★★★ | LLM04 · ASI04 |
| 15 | [Compliance mapper](projects/15-compliance-mapper/) | Evidence-based NIST AI RMF / EU AI Act gaps | ★★☆ | NIST · EU AI Act |

OWASP IDs use the **Top 10 for LLM Applications 2026** (LLMxx) and the **Top 10 for Agentic Applications 2026** (ASIxx). The 2026 LLM list renumbered several entries; see [Framework reference](#framework-reference).

## 12-stage AI Security Engineering roadmap

The projects are the tools; the [**ROADMAP**](ROADMAP.md) is the order to learn the skills behind them, from threat modeling to interpretability to responsible disclosure. Seven stages add a hands-on lab in [`labs/`](labs/) and three add a guide.

| Stages | Focus | Labs |
|---|---|---|
| 1–2 | Threat modeling, prompt injection, multi-turn jailbreaks | [threat model](labs/stage-01-threat-modeling/), [multi-turn harness](labs/stage-02-multi-turn-harness/) |
| 3–6 | MCP, RAG poisoning, privacy, agent identity | [secure MCP server](labs/stage-03-secure-mcp-server/), [RAG poisoning](labs/stage-04-rag-poisoning/), [tokenization + DP](labs/stage-05-tokenization-and-dp/), [auth broker](labs/stage-06-agent-auth-broker/) |
| 7–8 | Output guardrails, automated red teaming in CI | [output schema guard](labs/stage-07-output-schema-guard/) |
| 9–10 | Model extraction, mechanistic interpretability | [extraction detector](labs/stage-09-extraction-detector/), [interpretability](labs/stage-10-interpretability/) |
| 11–12 | Compliance, CVEs and disclosure | [responsible disclosure](labs/stage-12-responsible-disclosure/) |

**Build. Break. Audit. Repeat.**

## Suggested learning path (about 12 weeks)

```mermaid
flowchart LR
    A["Phase 1 · Weeks 1-3<br/>Break it<br/>02 → 01 → 05"] --> B["Phase 2 · Weeks 4-7<br/>Contain it<br/>03 → 07 → 12 → 04"]
    B --> C["Phase 3 · Weeks 8-10<br/>Harden data + supply chain<br/>06 → 09 → 14 → 11"]
    C --> D["Phase 4 · Weeks 11-12<br/>Operate + govern<br/>13 → 10 → 08 → 15"]
```

**Start with Project 02.** The red-team harness becomes your scoreboard: run it before and after each defense and put the numbers in each project's README.

## Quick start

```bash
git clone https://github.com/<you>/AI-Agent-Security-Projects.git
cd AI-Agent-Security-Projects
python -m pip install -r requirements-dev.txt     # pytest + pydantic
python -m pytest -q                               # 144 tests (103 projects + 41 labs), a few seconds
```

The projects use only the Python standard library (3.10+) and run with no API keys. Labs 3 and 7 use Pydantic. Project 04 needs Linux; its starter fails closed when network isolation is unavailable (trusted unit tests explicitly opt out).

## How each project folder works

```text
ROADMAP.md           # 12-stage learning roadmap
labs/stage-NN-name/  # roadmap labs (code + tests, or a guide)
projects/NN-name/
├── README.md        # why it matters, architecture, step-by-step build, acceptance tests, resume bullet
├── <starter>.py     # working minimal version (the "v0" you improve)
└── test_NN_*.py     # tests that define the behavior; keep them green as you extend
```

**Workflow for every project:**
1. Read the README and run the tests.
2. Break the starter: write a new test for an attack it misses.
3. Explore the example design using offline, synthetic simulations; do not integrate the prototype with operational services or SIEM workspaces.
4. Measure with Project 02 and record before/after numbers.
5. Write validated results in that project's README; treat the sample resume bullets as **future examples**, not completed achievements.

## Optional lab setup

| Need | Free option |
|---|---|
| Optional local study model | An offline model on a disconnected, isolated test machine using synthetic prompts only |
| An agent framework | LangGraph, OpenAI Agents SDK, or the MCP Python SDK |
| Simulated MCP tools | Local mock servers in an isolated container, with no external connections |
| Sandbox layer 2 | Docker + gVisor (`runsc`) |
| Log analysis | Offline synthetic log files or a local, disconnected test instance |

## Safety rules for this repo
- **Offline, isolated, self-study use only.** Do not scan or test third-party targets, public services, employer systems or live systems, even when technically reachable.
- Use **fake** secrets, canaries and personal data. Never commit real credentials (Project 05 can scan your own commits).
- Keep malicious test packages and attack pages **local**. Don't publish them to npm, PyPI or the web.
- No exploit code for third-party products. All attack examples are simulated and restricted to local, fictional test fixtures. Never use these examples for unauthorized access, testing, surveillance or interference.

## Framework reference

| OWASP LLM Top 10 (2026) | OWASP Agentic Top 10 (2026) |
|---|---|
| LLM01 Prompt Injection | ASI01 Agent Goal Hijack |
| LLM02 Sensitive Information Disclosure | ASI02 Tool Misuse and Exploitation |
| LLM03 Excessive Agency | ASI03 Identity and Privilege Abuse |
| LLM04 Supply Chain | ASI04 Agentic Supply Chain Vulnerabilities |
| LLM05 Data and Model Poisoning | ASI05 Unexpected Code Execution |
| LLM06 Unbounded Consumption | ASI06 Memory and Context Poisoning |
| LLM07 Misinformation | ASI07 Insecure Inter-Agent Communication |
| LLM08 Hidden Context Exposure (formerly System Prompt Leakage) | ASI08 Cascading Failures |
| LLM09 Vector and Embedding Weaknesses | ASI09 Human-Agent Trust Exploitation |
| LLM10 Improper Output Handling | ASI10 Rogue Agents |

Other references used across projects: **MCP specification 2026-07-28**, **NIST AI RMF 1.0** and **AI 600-1**, **EU AI Act** as amended by the 2026 Digital Omnibus, **MITRE ATLAS**.

## Mandatory scope, publication and security limitations

- The examples are educational prototypes with intentionally limited threat-model coverage. Passing unit tests alone does **not** establish safety against malicious AI inputs, unauthorized tool access, or sandbox escape.
- Project 04 is **not suitable for hostile or untrusted code**; do not run malicious, agent-generated or unknown scripts with this educational starter.
- Project 03 checks `tools/call` policy only; other MCP methods require separate authorization, validation, and transport security.
- Project 07 is an in-memory approval model; production requires authenticated approvers, persistent records, and a trustworthy execution boundary.
- Treat sample resume bullets as **illustrative ideas only**, not achievements to claim; describe only activities personally performed and independently verified.
- No warranties, certifications, legal/compliance determinations or suitability for production use are provided. Independent authorization and professional review would be required before any real-world use, which is outside this repository’s scope.

## Documenting self-study work
- Select 3–5 learning exercises and document their limitations, assumptions and results on synthetic test data only.
- Clearly label any metrics as **offline simulation results**, with their test fixture, methodology and sample size; do not invent or generalize results.
- Explain conceptual relationships between the MCP policy prototype (03), approval model (07), audit log (10), and compliance mapping exercise (15), without claiming an integrated or deployed control.
- Describe learning outcomes instead of claiming operational security effectiveness or real-world implementation.

## References
1. [OWASP Top 10 for LLM Applications](https://genai.owasp.org/llm-top-10/) and [2026 changes (CSA summary)](https://cloudsecurityalliance.org/blog/2026/10/21/the-owasp-top-10-for-llm-applications-2026-what-changed-and-why-it-matters)
2. [OWASP Top 10 for Agentic Applications 2026](https://genai.owasp.org/resource/owasp-top-10-for-agentic-application)
3. [Model Context Protocol specification 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28.md)
4. [NIST AI Risk Management Framework](https://www.nist.gov/itl/ai-risk-management-framework)
5. [European Parliament: Digital Omnibus on AI](https://www.europarl.europa.eu/legislative-train/package-digital-package/file-digital-omnibus-on-ai)
6. [MITRE ATLAS](https://atlas.mitre.org/)

---

*Independent self-study project for defensive and educational use. Not affiliated with OWASP, NIST, the EU or any vendor. Facts are a snapshot as of December 2026.*
