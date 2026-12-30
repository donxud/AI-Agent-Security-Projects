# 08 · Shadow AI Detector

> Flag unapproved LLM endpoints and model usage across your network.

**Difficulty:** ★★☆ · **Time:** 1 weekend · **Maps to:** OWASP LLM02 Sensitive Information Disclosure · NIST AI RMF GOVERN / MAP (know what AI you run)

## Why it matters
You can't secure AI you don't know about. Staff paste data into consumer chatbots, developers call model APIs with personal keys, and researchers run local models on lab machines. An inventory built from network logs is the first step of any AI governance program.

## Architecture

```mermaid
flowchart LR
    D["DNS logs"] --> N["Normalize<br/>host, user, dest"]
    P["Proxy / SWG logs"] --> N
    F["Firewall / NetFlow"] --> N
    E["EDR network events"] --> N
    N --> M["Match vs AI<br/>endpoint catalog"]
    M --> A{"Approved for<br/>this host / group?"}
    A -- Yes --> OK["Inventory only"]
    A -- No --> R["Finding: host, user,<br/>service, count, first/last seen"]
    R --> S["SIEM alert / weekly report"]
```

> **Privacy note:** use only the synthetic `sample_proxy_log.csv`. Monitoring real people's network activity is regulated by privacy and employment law and needs written authorization, a privacy review and notice to staff. That is outside this repo's scope.

## Run the starter

```bash
cd projects/08-shadow-ai-detector
python -m pytest -q
```

`shadow_ai.py` matches a CSV log against a catalog of AI API and web endpoints (wildcards for Azure OpenAI and Bedrock regions) plus common local model ports (Ollama 11434, LM Studio 1234), skips approved host/service pairs, and summarizes findings per host.

## Build it: step by step
1. **Export real logs** (DNS, proxy or firewall) from a lab or your own network, with permission.
2. **Maintain the catalog** in a separate file. Review it monthly; new AI services appear constantly.
3. **Define "approved"** with your governance team: which services, for which groups or hosts.
4. **Run it in your SIEM.** Defender XDR example:
   ```kql
   let AiDomains = dynamic(["api.openai.com","api.anthropic.com","generativelanguage.googleapis.com",
                            "openai.azure.com","api.mistral.ai","openrouter.ai"]);
   DeviceNetworkEvents
   | where Timestamp > ago(7d)
   | where RemoteUrl has_any (AiDomains) or RemotePort == 11434
   | summarize Connections = count(), FirstSeen = min(Timestamp), LastSeen = max(Timestamp)
       by DeviceName, InitiatingProcessAccountName, RemoteUrl
   | order by Connections desc
   ```
5. **Look beyond domains:** browser extensions with AI features, desktop apps, IDE plugins, and API keys in code (Project 05 / gitleaks).
6. **Respond with a path, not a block:** offer the approved alternative, then block if usage continues.
7. **Report trends** monthly: services discovered, users, departments, approved vs not.

## Acceptance tests
- [ ] Detects every service in the catalog, including regional subdomains
- [ ] Approved usage never alerts
- [ ] Local model servers on internal hosts are reported
- [ ] Report shows host, user, service, count and first/last seen

## Stretch goals
- TLS SNI and JA4 fingerprints for apps that use shared CDNs.
- Data-volume heuristics: large uploads to AI endpoints are higher risk.
- Correlate with your SaaS discovery tool's generative-AI app catalog.

## Study these
Microsoft Defender for Cloud Apps (generative AI catalog), Zeek DNS/SSL logs, your proxy's AI category filters.

## Example future resume bullet (only after implementing and measuring)
> Built a shadow-AI detector over DNS, proxy and EDR telemetry that discovered N unapproved AI services across M hosts and fed an AI governance inventory.
