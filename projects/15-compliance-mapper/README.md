# 15 · Compliance Mapper: NIST AI RMF and EU AI Act

> Check an agent's controls against NIST AI RMF and EU AI Act requirements and produce an evidence-backed gap report.

**Difficulty:** ★★☆ · **Time:** 1–2 weekends · **Maps to:** NIST AI RMF (GOVERN, MAP, MEASURE, MANAGE) · EU AI Act Arts. 9–15 and 50

## Why it matters
Security teams are asked "are we compliant?" and need an answer backed by evidence, not opinion. This project ties everything together: the other 14 projects produce the evidence (test reports, policies, logs); the mapper shows which requirements they satisfy and where the gaps are.

## Architecture

```mermaid
flowchart LR
    I["Agent inventory<br/>risk class, markets,<br/>controls + evidence"] --> S["Scope<br/>which requirements apply?"]
    S --> M["Map controls<br/>to requirements"]
    E["Evidence from<br/>Projects 01–14"] --> M
    M --> G["Gap report<br/>covered / partial / gap"]
    G --> P["Remediation plan<br/>owner + date"]
```

## Run the starter

```bash
cd projects/15-compliance-mapper
python -m pytest -q
python compliance_mapper.py example_inventory.json
```

`compliance_mapper.py` scopes requirements (NIST always; EU high-risk articles only for high-risk systems in the EU market; Art. 50 transparency for systems that interact with people), counts only **implemented** controls, and prints a Markdown gap table.

## Know the current dates (as of December 2026)
- **NIST AI RMF 1.0** (AI 100-1, 2023) and the **Generative AI Profile** (AI 600-1, July 2024) are the current final documents. NIST published the first draft revision of the RMF on 9 December 2026, with comments open until 8 February 2027.
- **EU AI Act:** the 2026 Digital Omnibus moved high-risk obligations to **2 December 2027** (stand-alone Annex III systems) and **2 August 2028** (AI in products under Annex I). Article 50 transparency duties largely kept their August 2026 date.

## Build it: step by step
1. **Expand the catalog** to subcategory level (e.g. NIST MEASURE 2.7 security and resilience; MANAGE 4.1 post-deployment monitoring) using the official texts. Paraphrase; link to the source.
2. **Add OWASP and ISO mappings:** OWASP LLM Top 10 (2026) and Agentic Top 10, and ISO/IEC 42001 clauses, so one control maps to many frameworks.
3. **Automate evidence collection:** read Project 02's latest report, Project 10's verify output, Project 11's CI results, and attach dates. Stale evidence (over 90 days old) counts as partial.
4. **Classify the system:** add a guided questionnaire for EU AI Act risk class (prohibited, high-risk, limited, minimal) with a "get legal review" outcome when unsure.
5. **Export** the gap report to Markdown and CSV for GRC tools.
6. **Add owners and due dates** to every gap; track closure over time.
7. **Review with a real stakeholder** (privacy officer, legal or GRC) and record their feedback.

## Acceptance tests
- [ ] Scope changes correctly with risk class and market
- [ ] Planned or stale controls never count as covered
- [ ] Every "covered" item links to dated evidence
- [ ] Report is readable by a non-technical reviewer

## Stretch goals
- Crosswalk to NIST CSF 2.0 and the NIST Cyber AI Profile (draft).
- Diff two reports to show progress between quarters.
- Generate an EU AI Act technical-documentation skeleton (Annex IV headings) from the inventory.

## Study these
NIST AI 100-1 and AI 600-1, EU AI Act (Regulation (EU) 2024/1689) as amended in 2026, ISO/IEC 42001, OWASP GenAI Security Project crosswalks.

## Example future resume bullet (only after implementing and measuring)
> Built an evidence-driven compliance mapper linking agent security controls to NIST AI RMF and EU AI Act requirements; produced gap reports with owners and dates used in AI governance reviews.

**Note:** this is a study tool, not legal advice. Have legal or compliance confirm risk classification and obligations.
