# Stage 12 Lab · Security Research and Responsible Disclosure

> Find a real vulnerability in an open-source AI framework, report it the right way, and get it fixed.

> Self-study only: offline, synthetic data, your own isolated machine. See [DISCLAIMER](../../DISCLAIMER.md).

**Learn:** coordinated vulnerability disclosure (CVD), security advisories and CVEs, CVSS scoring, AI bug bounty programs and their scope rules.

```mermaid
flowchart LR
    A["Pick target +<br/>read SECURITY.md"] --> B["Test in your<br/>own lab only"]
    B --> C["Confirm impact,<br/>minimal PoC"]
    C --> D["Private report<br/>(advisory / email / platform)"]
    D --> E["Maintainer triage<br/>+ fix"]
    E --> F["Advisory + CVE<br/>published"]
    F --> G["Your write-up<br/>(after fix)"]
```

## Where to look
Open-source agent frameworks, MCP servers and SDKs, RAG libraries, model-serving tools and notebooks. Typical real-world bug classes:
- **Unsafe deserialization** of model or pipeline files (pickle-based formats)
- **Code execution** through "eval", templating or tool sandboxes that aren't sandboxes
- **Path traversal and SSRF** in file-loading and URL-fetching tools
- **Missing authentication** on local servers that bind to all interfaces
- **Prompt injection to tool abuse** where the framework runs tools without checks

## Practice: step by step
1. **Choose a target** with an active maintainer and a `SECURITY.md`. Read its policy and scope first.
2. **Set up a local lab** with the exact version. Never test on anyone else's deployment.
3. **Hunt with intent:** read code paths where untrusted input meets files, network, shell or deserialization. Use Projects 11, 12 and 14 as your checklists.
4. **Confirm and minimize:** reproduce reliably, write the smallest proof that shows impact, and score it with CVSS.
5. **Report privately** using the project's channel (often GitHub private vulnerability reporting). Use the template below.
6. **Be patient and helpful:** answer questions, test the fix, agree a disclosure date (90 days is a common default).
7. **Publish after the fix:** the maintainer's advisory first (GitHub can assign a CVE as a CNA), then your write-up.

## Report template

```markdown
**Title:** [Bug class] in [component] allows [impact]
**Affected:** package name, versions (tested on X.Y.Z)
**Severity:** CVSS vector + score, and why
**Summary:** 2–3 sentences.
**Steps to reproduce:** numbered, from a clean install, minimal PoC.
**Impact:** what an attacker gains, under what conditions.
**Suggested fix:** if you have one.
**Disclosure:** I'll keep this private until a fix is released or [date].
```

## Programs and channels (December 2026)
- **Project's own channel:** GitHub private vulnerability reporting or the `SECURITY.md` contact. Usually the best first step.
- **Mozilla 0DIN:** GenAI bug bounty for vulnerabilities in LLMs and other generative models.
- **Vendor programs:** major AI vendors run their own bug bounty or safety programs; read each scope carefully, since many treat jailbreaks and some prompt-injection findings as out of scope.
- **huntr** stopped taking open-source vulnerability submissions in mid-2026 and moved to challenge-based competitions; check its current rules before relying on it.

## Rules
- **Legal note:** unauthorized access to computer systems is a crime in most countries, and bug bounty "safe harbor" only covers what a program's written scope allows. Read the project's license, `SECURITY.md` and any program terms first. If anything is unclear, ask the maintainer or get legal advice before testing. This guide is not legal advice.
- Never test hosted services, demo sites or other people's deployments, even of open-source software. Use a local install only.
- Only test software you run yourself, or systems explicitly in a program's scope.
- Don't access other people's data, even to "prove" impact.
- **Don't submit unverified AI-generated reports.** Maintainers are overwhelmed by low-quality reports; one confirmed, well-written finding beats ten guesses.

## Done when
- [ ] At least one confirmed vulnerability reported privately
- [ ] Fix verified and advisory published
- [ ] Public write-up linked from this repo

## Read
CERT/CC *Guide to Coordinated Vulnerability Disclosure*, ISO/IEC 29147, GitHub docs on private vulnerability reporting and security advisories, FIRST CVSS v4.0 specification, the 0DIN program policy.
