import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from shadow_ai import classify, detect_csv  # noqa: E402

LOG = os.path.join(os.path.dirname(__file__), "sample_proxy_log.csv")
APPROVED = {"Azure OpenAI": {"app-srv-*"}, "Anthropic API": {"dev-*"}}


def test_classify_known_and_wildcard_domains():
    assert classify("api.openai.com") == "OpenAI API"
    assert classify("myresource.openai.azure.com") == "Azure OpenAI"
    assert classify("bedrock-runtime.ca-central-1.amazonaws.com") == "AWS Bedrock runtime"
    assert classify("10.0.0.5:11434").startswith("Local model server")
    assert classify("www.example.org") is None


def test_approved_usage_is_not_flagged():
    findings = detect_csv(LOG, APPROVED)
    pairs = {(f["src_host"], f["service"]) for f in findings}
    assert ("app-srv-01", "Azure OpenAI") not in pairs
    assert ("dev-ws-02", "Anthropic API") not in pairs


def test_unapproved_usage_flagged_with_counts():
    findings = {(f["src_host"], f["service"]): f for f in detect_csv(LOG, APPROVED)}
    assert findings[("fin-laptop-07", "OpenAI API")]["count"] == 2
    assert ("lab-gpu-01", "Local model server (Ollama)") in findings
    assert ("hr-laptop-01", "AWS Bedrock runtime") in findings
    assert ("mkt-laptop-03", "OpenRouter") in findings
