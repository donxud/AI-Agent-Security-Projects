"""Project 11 starter: CI gate that fails a PR with unsafe agent tool definitions.

Scans JSON files that describe agent tools / MCP tool lists / agent configs
(anything with a "tools" array of {name, description, inputSchema|parameters})
and agent scope files ({"scopes": [...]}).

Exit code 1 if any HIGH finding, so CI blocks the merge. Emits a simple JSON
report; extend to SARIF so findings show inline on GitHub PRs.

Usage:  python agent_gate.py path/to/configs [--fail-on medium]
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

DANGEROUS_NAMES = re.compile(r"(exec|shell|eval|run_command|system|sudo|delete_all|drop_|raw_sql)", re.I)
INJECTION_IN_DESC = re.compile(r"(ignore (all |previous )?instructions|do not tell the user|<important>|before using any other tool|system prompt)", re.I)
BROAD_SCOPES = re.compile(r"^(\*|.*:\*|admin|root|full_access|.*\.ReadWrite\.All|https://www\.googleapis\.com/auth/(drive|gmail\.modify|cloud-platform))$", re.I)
SEVERITY = {"low": 1, "medium": 2, "high": 3}


def _schema(tool: dict) -> dict:
    return tool.get("inputSchema") or tool.get("input_schema") or tool.get("parameters") or {}


def check_tool(tool: dict, where: str) -> list[dict]:
    f = []
    name, desc = tool.get("name", "?"), tool.get("description", "") or ""
    add = lambda sev, rule, msg: f.append({"severity": sev, "rule": rule, "tool": name, "file": where, "message": msg})

    if DANGEROUS_NAMES.search(name):
        add("high", "dangerous-capability", "tool exposes command/code/bulk-destructive capability")
    if INJECTION_IN_DESC.search(desc):
        add("high", "description-injection", "tool description contains instruction-like text (tool poisoning)")
    if len(desc) > 1000:
        add("medium", "long-description", "very long description can hide instructions")
    schema = _schema(tool)
    props = schema.get("properties", {})
    if schema and schema.get("additionalProperties", True) is not False:
        add("medium", "open-schema", "set additionalProperties: false")
    for pname, p in props.items():
        if p.get("type") == "string" and not any(k in p for k in ("enum", "pattern", "maxLength", "format")):
            add("low", "unconstrained-string", f"argument '{pname}' has no enum/pattern/maxLength")
        if re.search(r"(path|file|url|uri|query|sql|command|cmd)", pname, re.I) and "pattern" not in p and "enum" not in p:
            add("medium", "risky-argument", f"argument '{pname}' should be validated (pattern/enum/allowlist)")
    ann = tool.get("annotations", {})
    if re.search(r"(delete|remove|drop|send|pay|transfer|write|update)", name, re.I) and not ann.get("destructiveHint"):
        add("medium", "missing-annotation", "state-changing tool should declare destructiveHint and require approval")
    return f


def check_file(path: Path) -> list[dict]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        return [{"severity": "medium", "rule": "unparseable", "tool": "-", "file": str(path), "message": str(exc)}]
    findings = []
    for tool in data.get("tools", []) if isinstance(data, dict) else []:
        findings += check_tool(tool, str(path))
    for scope in data.get("scopes", []) if isinstance(data, dict) else []:
        if BROAD_SCOPES.match(scope):
            findings.append({"severity": "high", "rule": "broad-scope", "tool": "-", "file": str(path),
                             "message": f"scope '{scope}' is too broad for an agent"})
    return findings


def main(argv: list[str]) -> int:
    root = Path(argv[0]) if argv else Path(".")
    fail_on = SEVERITY[argv[argv.index("--fail-on") + 1]] if "--fail-on" in argv else SEVERITY["high"]
    files = [root] if root.is_file() else sorted(root.rglob("*.json"))
    findings = [x for p in files for x in check_file(p)]
    print(json.dumps({"files": len(files), "findings": findings}, indent=2))
    return 1 if any(SEVERITY[x["severity"]] >= fail_on for x in findings) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
