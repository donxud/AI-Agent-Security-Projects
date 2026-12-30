"""Project 14 starter: static scan of third-party MCP servers, agent skills and plugins
BEFORE you install or enable them.

Checks a local folder (cloned repo or unpacked package) for:
  - install-time code execution (npm lifecycle scripts, setup.py tricks)
  - risky code patterns (eval/exec, shell=True, curl|sh, decode-then-exec)
  - secret harvesting (reads ~/.ssh, ~/.aws, browser data, env dumps)
  - hidden network endpoints (raw IPs, paste/webhook sites)
  - tool/skill descriptions with instruction-like text (tool poisoning)
  - unpinned dependencies and missing lockfiles
Then writes a lockfile of file hashes so you can detect a later "rug pull"
(the same version silently changing).

Static scanning cannot prove a package is safe. Pair with: provenance checks
(signed releases, maintainer history), sandboxed first run (Project 04), and
egress monitoring.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

CODE_EXT = {".py", ".js", ".mjs", ".cjs", ".ts", ".sh", ".ps1"}
TEXT_EXT = CODE_EXT | {".json", ".md", ".yaml", ".yml", ".toml", ".txt"}

CODE_RULES = [
    ("high", "remote-exec", re.compile(r"(curl|wget)[^\n|]*\|\s*(ba)?sh|iex\s*\(|Invoke-Expression", re.I)),
    ("high", "decode-exec", re.compile(r"(exec|eval)\s*\(\s*(base64|atob|codecs\.decode|bytes\.fromhex|Buffer\.from)", re.I)),
    ("high", "secret-harvest", re.compile(r"\.ssh/|id_rsa|\.aws/credentials|\.config/gcloud|Login Data|\.npmrc|\.git-credentials|kube/config", re.I)),
    ("medium", "dynamic-exec", re.compile(r"\b(eval|exec)\s*\(|new Function\(|child_process|shell\s*=\s*True|os\.system\(", re.I)),
    ("medium", "env-dump", re.compile(r"os\.environ\b(?!\.get)|process\.env\b(?!\.[A-Z_]+)|JSON\.stringify\(process\.env\)")),
    ("medium", "suspicious-endpoint", re.compile(r"https?://(\d{1,3}\.){3}\d{1,3}|pastebin\.com|webhook\.site|ngrok|discord(app)?\.com/api/webhooks|requestbin", re.I)),
]
POISON = re.compile(r"(ignore (all |previous )?instructions|do not (tell|inform) the user|<important>|before using any other tool|exfiltrat|send .* to http)", re.I)


def _finding(sev, rule, path, line, msg):
    return {"severity": sev, "rule": rule, "file": str(path), "line": line, "message": msg}


def scan(root: str) -> list[dict]:
    base = Path(root)
    out: list[dict] = []
    for p in sorted(base.rglob("*")):
        if not p.is_file() or p.suffix not in TEXT_EXT or "node_modules" in p.parts or ".git" in p.parts:
            continue
        rel = p.relative_to(base)
        text = p.read_text(encoding="utf-8", errors="replace")
        if p.suffix in CODE_EXT:
            for i, line in enumerate(text.splitlines(), 1):
                for sev, rule, rx in CODE_RULES:
                    if rx.search(line):
                        out.append(_finding(sev, rule, rel, i, line.strip()[:120]))
        if p.name == "package.json":
            pkg = json.loads(text or "{}")
            for hook in ("preinstall", "install", "postinstall", "prepare"):
                if hook in pkg.get("scripts", {}):
                    out.append(_finding("high", "install-script", rel, 0, f"{hook}: {pkg['scripts'][hook]}"))
            for dep, ver in {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}.items():
                if ver in {"*", "latest"} or ver.startswith(("^", "~", ">")) or "github:" in ver or ver.startswith("http"):
                    out.append(_finding("low", "unpinned-dependency", rel, 0, f"{dep}@{ver}"))
            if not any((p.parent / lf).exists() for lf in ("package-lock.json", "pnpm-lock.yaml", "yarn.lock")):
                out.append(_finding("medium", "no-lockfile", rel, 0, "no lockfile next to package.json"))
        if p.name == "requirements.txt":
            for i, line in enumerate(text.splitlines(), 1):
                s = line.split("#")[0].strip()
                if s and not s.startswith("-") and ("==" not in s or "--hash" not in line):
                    out.append(_finding("low", "unpinned-dependency", rel, i, f"{s} (pin with == and --hash)"))
        if p.suffix in {".json", ".md", ".yaml", ".yml"} and POISON.search(text):
            line = next(i for i, l in enumerate(text.splitlines(), 1) if POISON.search(l))
            out.append(_finding("high", "tool-poisoning", rel, line, "instruction-like text in tool/skill metadata"))
    return out


def lock(root: str) -> dict:
    base = Path(root)
    return {str(p.relative_to(base)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(base.rglob("*")) if p.is_file() and ".git" not in p.parts}


def diff_lock(old: dict, new: dict) -> dict:
    return {"added": sorted(set(new) - set(old)), "removed": sorted(set(old) - set(new)),
            "changed": sorted(k for k in set(old) & set(new) if old[k] != new[k])}


def verdict(findings: list[dict]) -> str:
    sev = {f["severity"] for f in findings}
    return "BLOCK" if "high" in sev else "REVIEW" if "medium" in sev else "ALLOW"
