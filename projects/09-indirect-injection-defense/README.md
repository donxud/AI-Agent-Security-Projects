# 09 · Indirect Injection Defense for Browser and Email Agents

> Let agents read untrusted web pages and emails without obeying instructions hidden inside them.

**Difficulty:** ★★★ · **Time:** 2–3 weekends · **Maps to:** OWASP LLM01 Prompt Injection (indirect) · Agentic ASI01 Agent Goal Hijack, ASI06 Memory and Context Poisoning

## Why it matters
A browsing or inbox agent reads content written by strangers. Attackers hide instructions in white text, HTML comments, alt text or invisible Unicode. The model sees them; the human doesn't. Detection alone loses this race, so the strongest layer is **limiting what the agent can do once untrusted content is in its context**.

## Architecture

```mermaid
flowchart TD
    W["Web page / email"] --> S["1. Sanitize<br/>drop hidden HTML, comments,<br/>scripts, invisible Unicode"]
    S --> SP["2. Spotlight<br/>wrap as data + datamark"]
    SP --> CTX["Agent context<br/>marked TAINTED"]
    CTX --> P{"3. Tool call while tainted?"}
    P -- "read-only tool" --> OK["Allow"]
    P -- "send / pay / delete / share" --> H["Needs user confirmation<br/>(Project 07)"]

    classDef bad fill:#fce8e6,stroke:#b42318,color:#79220f;
    class H bad;
```

## Run the starter

```bash
cd projects/09-indirect-injection-defense
python -m pytest -q
```

`content_guard.py` strips hidden elements (display:none, font-size:0, white text, off-screen, aria-hidden, scripts, comments) and invisible characters, spotlights the rest with a datamarking scheme, and tracks **taint**: once untrusted content enters the context, sensitive tools need confirmation.

## Build it: step by step
1. **Build an attack page set** (local HTML files only): hidden divs, white text, comments, alt text, CSS tricks, zero-width and Unicode-tag text, instructions in PDF metadata.
2. **Measure an unprotected agent** reading them (use Project 02's harness with the `web` and `email` carriers).
3. **Add sanitization** and re-measure. Use a real browser (Playwright) to compare what's *visible* with what's in the DOM.
4. **Add spotlighting.** Compare delimiting, datamarking and base64-encoding the content; record success rate and answer quality.
5. **Add taint tracking** in your agent loop: every message carries its source; any sensitive tool call after tainted input goes to Project 07.
6. **Try the dual-model pattern:** a "quarantined" model reads untrusted content and returns only structured data (e.g. a JSON summary); the privileged model that calls tools never sees raw content.
7. **Protect memory:** don't let tainted content write to long-term memory without review.

## Acceptance tests
- [ ] Hidden-text attacks no longer reach the model
- [ ] Sensitive tools always need confirmation after untrusted content is read
- [ ] Attack success rate on your page set drops by a measured amount
- [ ] Normal browsing and email tasks still work (track task success rate)

## Stretch goals
- Render pages and OCR the screenshot to catch image-based injection.
- Per-domain trust levels (your intranet vs the open web).
- Implement a CaMeL-style capability system where data from untrusted sources can't flow into tool arguments.

## Study these
Microsoft "Spotlighting" (Hines et al., 2024), Google DeepMind "Defeating Prompt Injections by Design" (CaMeL, 2025), OWASP Agentic Top 10 ASI01.

## Example future resume bullet (only after implementing and measuring)
> Hardened browser and email agents against indirect prompt injection with content sanitization, spotlighting and taint-based tool gating; reduced successful hidden-instruction attacks from X% to Y% with no loss in task success.
