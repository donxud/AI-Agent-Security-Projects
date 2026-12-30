"""Project 15 starter: map an agent's security controls to NIST AI RMF and the EU AI Act.

Input: an inventory JSON describing the agent and which controls exist, with
evidence links (test reports, configs, logs) -- ideally the outputs of
Projects 01-14.
Output: a gap report in Markdown: which requirements are covered, by what
evidence, and what is missing.

The requirement catalog below is a SIMPLIFIED study aid. It paraphrases the
frameworks and is not legal advice. Check the official texts:
  - NIST AI RMF 1.0 (AI 100-1) + Generative AI Profile (AI 600-1)
  - EU AI Act (Regulation (EU) 2024/1689), as amended by the 2026 Digital Omnibus
"""
from __future__ import annotations

import json
import math
import sys

# requirement id -> (framework, short title, controls that can satisfy it)
CATALOG = {
    "NIST-GOVERN": ("NIST AI RMF", "Govern: policies, roles, accountability, third-party risk",
                    {"ai_policy", "owner_assigned", "supply_chain_scan"}),
    "NIST-MAP": ("NIST AI RMF", "Map: context, intended use, risks and impacts identified",
                 {"threat_model", "data_inventory", "shadow_ai_inventory"}),
    "NIST-MEASURE": ("NIST AI RMF", "Measure: risks tested and tracked with metrics",
                     {"red_team", "injection_eval", "output_verification_tests"}),
    "NIST-MANAGE": ("NIST AI RMF", "Manage: risks treated, monitored, incidents handled",
                    {"incident_runbook", "circuit_breaker", "audit_log", "approval_gate"}),
    "EU-ART9": ("EU AI Act", "Art. 9 risk management system (high-risk)", {"threat_model", "red_team"}),
    "EU-ART10": ("EU AI Act", "Art. 10 data and data governance (high-risk)", {"data_inventory", "rag_acl", "pii_redaction"}),
    "EU-ART12": ("EU AI Act", "Art. 12 record-keeping / automatic logs (high-risk)", {"audit_log"}),
    "EU-ART13": ("EU AI Act", "Art. 13 transparency and instructions for use (high-risk)", {"model_card", "user_docs"}),
    "EU-ART14": ("EU AI Act", "Art. 14 human oversight (high-risk)", {"approval_gate", "circuit_breaker"}),
    "EU-ART15": ("EU AI Act", "Art. 15 accuracy, robustness and cybersecurity (high-risk)",
                 {"injection_firewall", "sandbox", "mcp_proxy", "output_verification_tests", "ci_gate"}),
    "EU-ART50": ("EU AI Act", "Art. 50 transparency: users told they are interacting with AI", {"ai_disclosure"}),
}

PROJECT_CONTROLS = {   # which control each project in this repo provides
    "01": "injection_firewall", "02": "red_team", "03": "mcp_proxy", "04": "sandbox", "05": "pii_redaction",
    "06": "rag_acl", "07": "approval_gate", "08": "shadow_ai_inventory", "09": "injection_eval", "10": "audit_log",
    "11": "ci_gate", "12": "output_verification_tests", "13": "circuit_breaker", "14": "supply_chain_scan",
}


def applicable(inv: dict) -> list[str]:
    reqs = [r for r in CATALOG if r.startswith("NIST")]
    if inv.get("eu_market"):
        reqs.append("EU-ART50") if inv.get("interacts_with_people") else None
        if inv.get("eu_risk_class") == "high":
            reqs += ["EU-ART9", "EU-ART10", "EU-ART12", "EU-ART13", "EU-ART14", "EU-ART15"]
    return reqs


def assess(inv: dict) -> list[dict]:
    have = {c["id"]: c for c in inv.get("controls", []) if c.get("status") == "implemented"}
    rows = []
    for rid in applicable(inv):
        fw, title, needs = CATALOG[rid]
        met = sorted(needs & set(have))
        status = "covered" if len(met) >= math.ceil(len(needs) / 2) else "partial" if met else "gap"
        rows.append({"id": rid, "framework": fw, "requirement": title, "status": status, "met_by": met,
                     "missing": sorted(needs - set(have)), "evidence": [have[m].get("evidence", "") for m in met]})
    return rows


def to_markdown(inv: dict, rows: list[dict]) -> str:
    icon = {"covered": "✅", "partial": "⚠️", "gap": "❌"}
    out = [f"# Control gap report: {inv.get('system', 'unnamed agent')}", "",
           "| Requirement | Status | Met by | Missing |", "|---|---|---|---|"]
    for r in rows:
        out.append(f"| {r['requirement']} | {icon[r['status']]} {r['status']} | {', '.join(r['met_by']) or '-'} "
                   f"| {', '.join(r['missing']) or '-'} |")
    gaps = sum(r["status"] == "gap" for r in rows)
    out += ["", f"**{len(rows)} requirements checked, {gaps} gaps.** Study aid only, not legal advice."]
    return "\n".join(out)


if __name__ == "__main__":
    inv = json.load(open(sys.argv[1], encoding="utf-8"))
    print(to_markdown(inv, assess(inv)))
