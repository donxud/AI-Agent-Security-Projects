import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from pii_scanner import redact, scan  # noqa: E402

# All values below are fake test data.
AWS = "AKIA" + "ABCDEFGHIJKLMNOP"
GH = "ghp_" + "a1B2c3D4e5F6g7H8i9J0k1L2m3N4o5P6q7R8"


def kinds(text):
    return {f.kind for f in scan(text)}


def test_cloud_and_code_tokens():
    assert {"AWS_ACCESS_KEY", "GITHUB_TOKEN"} <= kinds(f"key {AWS} and {GH}")


def test_private_key_block():
    hdr = "PRIVATE" + " KEY"  # built at runtime so secret scanners do not flag this fake key
    pem = f"-----BEGIN {hdr}-----\nMIIBVgIBADANBgkqhkiG9w0BAQEFAASC\n-----END {hdr}-----"
    assert "PRIVATE_KEY" in kinds(pem)


def test_credit_card_requires_luhn():
    assert "CREDIT_CARD" in kinds("card 4111 1111 1111 1111")
    assert "CREDIT_CARD" not in kinds("order 1234 5678 9012 3456")


def test_sin_requires_luhn():
    assert "CA_SIN" in kinds("SIN 046 454 286")
    assert "CA_SIN" not in kinds("ref 123 456 789")


def test_generic_key_needs_entropy():
    assert "GENERIC_API_KEY" in kinds("api_key = 'Zk8$wQ2pL9xR4tV7mN3bC6'".replace("$", "a"))
    assert "GENERIC_API_KEY" not in kinds("password: aaaaaaaaaaaaaaaaaaaa")


def test_redaction_replaces_values_and_hides_preview():
    text = f"Email jane.doe@example.com, key {AWS}"
    out, findings = redact(text)
    assert "jane.doe@example.com" not in out and AWS not in out
    assert "[REDACTED:EMAIL]" in out and "[REDACTED:AWS_ACCESS_KEY]" in out
    assert all(len(f.preview) <= 5 for f in findings)


def test_clean_text_untouched():
    out, findings = redact("The meeting is on Tuesday at 10.")
    assert findings == [] and out == "The meeting is on Tuesday at 10."
