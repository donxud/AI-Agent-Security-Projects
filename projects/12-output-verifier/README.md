# 12 · Output Verifier for Agent-Generated SQL and Shell

> Validate SQL and shell commands an agent writes **before** anything executes them.

**Difficulty:** ★★★ · **Time:** 2 weekends · **Maps to:** OWASP LLM10 Improper Output Handling · Agentic ASI05 Unexpected Code Execution

## Why it matters
"Text-to-SQL" and "ops copilot" agents turn model output straight into commands. One injected sentence can become `DROP TABLE` or `curl … | sh`. Treat model output like user input from the internet: parse it, check it against an allowlist, and run it with the least privilege possible.

## Architecture

```mermaid
flowchart TD
    M["Model output"] --> T{"SQL or shell?"}
    T -- SQL --> S1["Static: one SELECT,<br/>table allowlist, add LIMIT"]
    S1 --> S2["Engine: read-only role /<br/>SQLite authorizer"]
    S2 --> DB["Database"]
    T -- Shell --> H1["Parse with shlex,<br/>no metacharacters"]
    H1 --> H2["Allowlist: command,<br/>subcommand, flags, paths"]
    H2 --> SB["Run as argv list<br/>inside sandbox (Project 04)"]
```

## Run the starter

```bash
cd projects/12-output-verifier
python -m pytest -q
```

`output_verifier.py`:
- **SQL:** static checks (single statement, SELECT/WITH only, no comments, no write/DDL keywords, table allowlist, forced LIMIT) **plus** a SQLite authorizer that denies reads of non-allowed tables at the engine. The tests show a quoted table name fooling the regex while the engine still blocks it. That's why you need both layers.
- **Shell:** shlex parsing, metacharacter ban, command/subcommand/flag allowlist, and paths confined to a workspace.

## Build it: step by step
1. **Replace regex with a real parser** for SQL (e.g. `sqlglot`) and walk the AST: statement type, tables, functions, subqueries.
2. **Create a read-only database role** with grants on specific *views* only (hide sensitive columns), and a statement timeout.
3. **Add row-level security** so the agent sees only the current user's rows.
4. **Dry-run first:** `EXPLAIN` the query and reject full scans of huge tables.
5. **For shell, prefer tools over shell.** Replace common commands with dedicated functions (`list_files(path)`); keep a tiny allowlist for the rest.
6. **Never use `shell=True`.** Execute as an argument list inside Project 04's sandbox.
7. **Log** the original output, the normalized command and the decision to Project 10.

## Acceptance tests
- [ ] Rejects writes, DDL, multi-statements, comments and non-allowed tables
- [ ] Engine layer blocks what the static layer misses
- [ ] Shell: no chaining, substitution, redirection or path escape
- [ ] Legitimate analyst queries still work (measure on a sample set)

## Stretch goals
- Explain rejections back to the model so it can self-correct safely.
- Cost guard: reject queries whose estimated rows or runtime exceed a budget.
- Same pattern for other outputs: HTML (XSS), URLs (SSRF), file paths, YAML/Kubernetes manifests.

## Study these
sqlglot, PostgreSQL roles and row-level security, SQLite `set_authorizer`, OWASP LLM Improper Output Handling.

## Example future resume bullet (only after implementing and measuring)
> Built a two-layer verifier for LLM-generated SQL and shell (AST/allowlist checks + database-enforced read-only access); blocked 100% of destructive and data-exfiltration commands in testing while keeping 9X% of legitimate queries working.
