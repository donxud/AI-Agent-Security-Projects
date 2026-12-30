# 11 · CI/CD Security Gate for Agents

> Fail pull requests that add unsafe tool schemas or overly broad agent scopes.

**Difficulty:** ★★☆ · **Time:** 1 weekend · **Maps to:** OWASP LLM03 Excessive Agency, LLM04 Supply Chain · Agentic ASI02 Tool Misuse, ASI04 Agentic Supply Chain

## Why it matters
Agent capabilities are defined in code and config: tool schemas, MCP manifests, OAuth scopes. One PR that adds `run_shell` or `Files.ReadWrite.All` can turn a harmless assistant into a remote-control tool. Catching that in review is cheaper than catching it in production.

## Architecture

```mermaid
flowchart LR
    PR["Pull request"] --> CI["GitHub Actions"]
    CI --> G["agent_gate.py<br/>scan tool JSON + scopes"]
    G --> D{"HIGH findings?"}
    D -- No --> M["Merge allowed"]
    D -- Yes --> B["Build fails<br/>findings in PR"]
    B --> F["Developer fixes or<br/>security approves exception"]

    classDef bad fill:#fce8e6,stroke:#b42318,color:#79220f;
    class B bad;
```

## Run the starter

```bash
cd projects/11-cicd-agent-security-gate
python -m pytest -q
python agent_gate.py examples        # exit 0
python agent_gate.py bad-examples    # exit 1
```

Rules in `agent_gate.py`: dangerous capabilities (shell/exec/bulk delete), **instruction-like text in tool descriptions** (tool poisoning), schemas without `additionalProperties: false`, unconstrained strings, risky argument names (path, url, sql, command) without validation, state-changing tools missing `destructiveHint`, and broad OAuth scopes.

## Build it: step by step
1. **Find where tools are defined** in your repos (MCP server code, `tools.json`, LangChain/OpenAI function schemas) and export them to JSON in CI.
2. **Add the workflow** (`.github/workflows/agent-gate.yml`):
   ```yaml
   name: agent-security-gate
   on: [pull_request]
   jobs:
     gate:
       runs-on: ubuntu-latest
       steps:
         - uses: actions/checkout@v4
         - uses: actions/setup-python@v5
           with: { python-version: "3.12" }
         - run: python projects/11-cicd-agent-security-gate/agent_gate.py agents/ --fail-on high
   ```
3. **Output SARIF** so findings appear inline in the PR's "Files changed" tab via GitHub code scanning.
4. **Diff mode:** report only findings introduced by this PR, so legacy issues don't block every merge.
5. **Exceptions:** allow a reviewed `# agent-gate: allow <rule> <ticket>` comment, and require security team approval (CODEOWNERS) for it.
6. **Add Semgrep rules** for code-level risks (e.g. `subprocess` with `shell=True` inside tool handlers).
7. **Run Project 02's harness** as a second CI job for agents with changed tools.

## Acceptance tests
- [ ] Good example passes, bad example fails with every expected rule
- [ ] Findings appear as PR annotations
- [ ] Only new findings block the PR
- [ ] Exceptions require a ticket and a security approver

## Stretch goals
- Score each agent's total "blast radius" (sum of tool risk × scope) and fail if it grows.
- Check MCP server versions against a pinned allowlist (link to Project 14).
- Pre-commit hook for local feedback before CI.

## Study these
GitHub code scanning + SARIF, Semgrep, MCP tool annotations (`readOnlyHint`, `destructiveHint`), OWASP Agentic Top 10.

## Example future resume bullet (only after implementing and measuring)
> Built a CI security gate for agent tool definitions and OAuth scopes with SARIF PR annotations; blocked N risky capability changes before production.
