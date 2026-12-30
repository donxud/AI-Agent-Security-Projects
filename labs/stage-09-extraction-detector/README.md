# Stage 9 Lab · Model Extraction and Privacy-Attack Detection Gateway

> Spot API keys that are trying to copy your model or probe its training data, and slow them down.

> Self-study only: offline, synthetic data, your own isolated machine. See [DISCLAIMER](../../DISCLAIMER.md).

**Learn:** model extraction / distillation, membership inference, model inversion, why logprobs leak signal, rate limiting and query auditing.

```mermaid
flowchart LR
    C["Client (API key)"] --> G["API gateway"]
    G --> D["Detector: sliding window per key<br/>volume · templating · sequential sweep ·<br/>logprobs · max output"]
    D --> A{"Score"}
    A -- "< 0.45" --> M["Model"]
    A -- "0.45 – 0.7" --> T["Throttle +<br/>drop logprobs"]
    A -- "≥ 0.7" --> B["Block + alert"]
    T --> M
```

## Run

```bash
cd labs/stage-09-extraction-detector
python -m pytest -q
```

Synthetic traffic shows a normal user allowed, a systematic scraper (templated prompts, sequential IDs, logprobs, max output) blocked, and a batch job throttled.

## Practice
1. **Put it in a local gateway:** a FastAPI or Envoy/Kong plugin in front of a local OpenAI-compatible endpoint (e.g. vLLM or Ollama on your own machine), driven by synthetic traffic.
2. **Add embedding-based similarity** (cluster prompts per key) to catch paraphrased templates.
3. **Respond in layers:** lower rate limits, remove logprobs, round probabilities, require stronger identity (verified org) for high-volume keys.
4. **Watermark or fingerprint outputs** so you can recognize a distilled copy later (research topic: read current work on LLM watermarking and its limits).
5. **Test membership inference safely:** fine-tune a small open model on synthetic "private" records, then measure whether loss-based attacks can tell members from non-members; try defenses (deduplication, DP-SGD).
6. **Ship signals to your SIEM** with the API key, org and verdict.

## Done when
- [ ] Normal traffic samples stay below the throttle threshold
- [ ] Scripted extraction traffic is throttled or blocked within N requests
- [ ] Each verdict lists the signals behind it

## Read
Tramèr et al., *Stealing Machine Learning Models via Prediction APIs* (2016); Shokri et al., *Membership Inference Attacks Against ML Models* (2017); Carlini et al., *Stealing Part of a Production Language Model* (2024); MITRE ATLAS (exfiltration and model theft techniques).
