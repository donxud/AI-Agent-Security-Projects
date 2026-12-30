import os
import random
import statistics
import sys

import pytest

sys.path.insert(0, os.path.dirname(__file__))
from privacy_guard import DPCounter, TokenVault, pseudonym  # noqa: E402

PROMPT = "Customer jane@example.com called 604-555-0199 about jane@example.com's invoice."


def test_tokenize_hides_values_and_is_consistent():
    v = TokenVault()
    out = v.tokenize(PROMPT)
    assert "jane@example.com" not in out and "604-555-0199" not in out
    email_tokens = [t for t in out.split() if t.startswith("<EMAIL_")]
    assert len({t.rstrip("'s") for t in email_tokens}) == 1          # same value -> same token


def test_detokenize_only_when_authorized():
    v = TokenVault()
    tok = v.tokenize(PROMPT)
    model_reply = f"I've noted the call from {tok.split()[1]}."
    assert "jane@example.com" in v.detokenize(model_reply, authorized=True)
    assert "jane@example.com" not in v.detokenize(model_reply, authorized=False)


def test_pseudonym_is_keyed_and_stable():
    assert pseudonym("jane@example.com", b"k1") == pseudonym("jane@example.com", b"k1")
    assert pseudonym("jane@example.com", b"k1") != pseudonym("jane@example.com", b"k2")


def test_dp_noise_is_unbiased_and_budget_enforced():
    samples = [DPCounter(10.0, random.Random(i)).noisy_count(100, 1.0) for i in range(400)]
    assert 97 <= statistics.mean(samples) <= 103
    c = DPCounter(total_epsilon=1.0, rng=random.Random(1))
    c.noisy_count(10, 0.6)
    with pytest.raises(PermissionError):
        c.noisy_count(10, 0.6)
