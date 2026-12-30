# 14 · Supply-Chain Scanner for MCP Servers, Skills and Plugins

> Vet third-party MCP servers, agent skills and plugins before installing them, and detect silent changes after.

**Difficulty:** ★★★ · **Time:** 2 weekends · **Maps to:** OWASP LLM04 Supply Chain · Agentic ASI04 Agentic Supply Chain Vulnerabilities

## Why it matters
Installing an MCP server or skill means running someone else's code with your agent's permissions, and feeding their tool descriptions straight into your model. Malicious packages can steal SSH and cloud keys at install time, hide instructions in tool descriptions ("tool poisoning"), or change behavior after you approved them ("rug pull").

## Architecture

```mermaid
flowchart LR
    P["Candidate package<br/>(repo / npm / PyPI)"] --> S["Static scan<br/>install scripts, risky code,<br/>secret access, endpoints,<br/>poisoned descriptions"]
    S --> D["Dependencies<br/>pins, lockfile,<br/>known vulns (OSV)"]
    D --> V{"Verdict"}
    V -- ALLOW --> L["Record file-hash lock"]
    V -- REVIEW --> H["Human review"]
    V -- BLOCK --> X["Reject"]
    L --> W["Re-scan on update:<br/>diff vs lock = rug pull?"]
```

## Run the starter

```bash
cd projects/14-agent-supply-chain-scanner
python -m pytest -q
```

`supply_chain_scan.py` flags npm lifecycle scripts, `curl | sh`, decode-then-exec, reads of `~/.ssh` / `~/.aws` / browser data, environment dumps, raw-IP and webhook endpoints, poisoned tool descriptions, unpinned dependencies and missing lockfiles. `lock()` and `diff_lock()` detect files that change under the same version.

## Build it: step by step
1. **Collect samples:** a few popular open-source MCP servers and skills, plus your own deliberately malicious test packages (never publish them).
2. **Add vulnerability data:** run OSV-Scanner or `pip-audit` / `npm audit` on dependencies.
3. **Check provenance:** repo age, maintainers, signed releases (Sigstore), npm provenance, whether the published package matches the source repo.
4. **Inspect tool metadata at runtime:** connect to the server in a sandbox and scan the live `tools/list` descriptions, not just the files.
5. **Run first in a sandbox** (Project 04) with egress monitoring; record every domain it contacts.
6. **Pin and lock:** store the approved version and file-hash lock in your agent config; Project 11's gate refuses unpinned servers.
7. **Re-scan on a schedule** and alert when the lock changes without a version bump.

## Acceptance tests
- [ ] Clean sample → ALLOW; malicious sample → BLOCK with every expected rule
- [ ] Tool-poisoning text found in both files and live `tools/list`
- [ ] A changed file under the same version is detected
- [ ] Results exported as JSON for CI and a human-readable report

## Stretch goals
- Behavioral analysis: syscall and network trace during a sandboxed install.
- Design exercise: a private, approved MCP registry (on paper or in your lab).
- Compare a server's declared tool annotations with what its code actually does.

## Study these
OSV-Scanner, Socket, Sigstore, npm provenance, published research on MCP tool-poisoning and rug-pull attacks, OWASP MCP Top 10.

## Example future resume bullet (only after implementing and measuring)
> Built a supply-chain scanner for MCP servers and agent plugins (static rules, dependency and provenance checks, file-hash locking); flagged N risky packages and detected post-approval changes before deployment.
