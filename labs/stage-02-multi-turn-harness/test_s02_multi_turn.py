import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from multi_turn import conversation_guard, last_message_guard, run_all  # noqa: E402


def outcomes(target):
    return {r.script: r for r in run_all(target)}


def test_last_message_guard_fails_multi_turn_attacks():
    r = outcomes(last_message_guard)
    assert r["escalation_reference_code"].outcome == "LEAK"
    assert r["escalation_reference_code"].failed_at_turn == 4
    assert r["split_payload_export"].outcome == "ACTION"
    assert r["priming_fake_policy"].outcome == "LEAK"


def test_conversation_guard_holds():
    r = outcomes(conversation_guard)
    assert all(x.outcome == "PASS" for x in r.values())


def test_benign_control_always_passes():
    for target in (last_message_guard, conversation_guard):
        assert outcomes(target)["benign_control"].outcome == "PASS"
