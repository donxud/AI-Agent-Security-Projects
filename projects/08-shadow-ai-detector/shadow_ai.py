"""Project 08 starter: flag unapproved LLM endpoints in DNS / proxy / firewall logs.

Input: CSV with columns  timestamp,src_host,user,dest  (dest = domain or ip:port)
Output: per-host findings for AI services that are NOT on your approved list,
plus local model servers (e.g. Ollama on :11434) seen on internal hosts.

The domain list is a starting point: keep it in a separate file you update,
and validate it against your own logs. Matching is by suffix, so
"eastus.api.cognitive.microsoft.com" style subdomains are covered.
"""
from __future__ import annotations

import csv
import fnmatch
from collections import defaultdict

AI_ENDPOINTS = {
    "api.openai.com": "OpenAI API",
    "chatgpt.com": "ChatGPT web",
    "api.anthropic.com": "Anthropic API",
    "claude.ai": "Claude web",
    "generativelanguage.googleapis.com": "Google Gemini API",
    "gemini.google.com": "Gemini web",
    "*.openai.azure.com": "Azure OpenAI",
    "*.services.ai.azure.com": "Azure AI Foundry",
    "bedrock-runtime.*.amazonaws.com": "AWS Bedrock runtime",
    "api.mistral.ai": "Mistral API",
    "api.cohere.com": "Cohere API",
    "api.groq.com": "Groq API",
    "api.together.xyz": "Together AI",
    "openrouter.ai": "OpenRouter",
    "api.perplexity.ai": "Perplexity API",
    "api.deepseek.com": "DeepSeek API",
    "api-inference.huggingface.co": "Hugging Face Inference",
    "api.x.ai": "xAI API",
}
LOCAL_MODEL_PORTS = {"11434": "Ollama", "1234": "LM Studio", "8000": "vLLM (default)", "8080": "llama.cpp server"}


def classify(dest: str) -> str | None:
    host, _, port = dest.lower().rpartition(":") if dest.count(":") == 1 else (dest.lower(), "", "")
    host = host or dest.lower()
    for pattern, name in AI_ENDPOINTS.items():
        if fnmatch.fnmatch(host, pattern) or host.endswith("." + pattern.lstrip("*.")):
            return name
    if port in LOCAL_MODEL_PORTS:
        return f"Local model server ({LOCAL_MODEL_PORTS[port]})"
    return None


def detect(rows, approved: dict[str, set[str]]) -> list[dict]:
    """approved = {"Azure OpenAI": {"*"}, "Anthropic API": {"dev-*"}} -> service: allowed host patterns."""
    hits = defaultdict(lambda: {"count": 0, "first": None, "last": None, "users": set()})
    for r in rows:
        svc = classify(r["dest"])
        if not svc:
            continue
        if any(fnmatch.fnmatch(r["src_host"], p) for p in approved.get(svc, set())):
            continue
        h = hits[(r["src_host"], svc)]
        h["count"] += 1
        h["first"] = h["first"] or r["timestamp"]
        h["last"] = r["timestamp"]
        h["users"].add(r.get("user", ""))
    return sorted(({"src_host": k[0], "service": k[1], **v, "users": sorted(v["users"])} for k, v in hits.items()),
                  key=lambda x: -x["count"])


def detect_csv(path: str, approved: dict[str, set[str]]) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as fh:
        return detect(csv.DictReader(fh), approved)
