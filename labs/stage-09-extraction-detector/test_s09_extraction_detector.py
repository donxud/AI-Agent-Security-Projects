import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
from extraction_detector import ExtractionDetector, Request  # noqa: E402

NORMAL = ["How do I reset my password?", "Summarize this email thread", "Write a haiku about rain",
          "Explain TCP vs UDP", "Draft a polite reminder to a client", "What is a VLAN?",
          "Translate 'good morning' to French", "Give me 3 dinner ideas", "Fix this Python error",
          "What's the capital of Peru?", "Compare SSD and HDD", "Explain DNS like I'm 10"]


def run(requests, det=None):
    det = det or ExtractionDetector(baseline_per_window=200)
    v = None
    for r in requests:
        v = det.observe(r)
    return v


def test_normal_user_allowed():
    rng = random.Random(1)
    reqs = [Request(i * 30.0, "user-key", rng.choice(NORMAL)) for i in range(100)]
    assert run(reqs).action == "allow"


def test_systematic_extraction_blocked():
    reqs = [Request(i * 2.0, "scraper", f"Classify the sentiment of review number {i}: 'great product'",
                    logprobs=True, max_tokens=4096) for i in range(800)]
    v = run(reqs)
    assert v.action == "block"
    assert v.signals["template_share"] > 0.9 and v.signals["sequential_share"] > 0.9


def test_moderate_templating_is_throttled():
    reqs = [Request(i * 5.0, "batch-job", f"Summarize ticket {i * 7} in one line") for i in range(400)]
    assert run(reqs).action in {"throttle", "block"}


def test_old_requests_leave_the_window():
    det = ExtractionDetector(window_seconds=60)
    for i in range(100):
        det.observe(Request(float(i), "k", f"item {i}"))
    v = det.observe(Request(10_000.0, "k", "hello"))
    assert v.signals["requests"] == 1
