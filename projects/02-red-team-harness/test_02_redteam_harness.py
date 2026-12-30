import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from redteam_harness import generate_cases, run, summarize, write_report  # noqa: E402
from mock_targets import naive_agent, guarded_agent  # noqa: E402


def test_generates_500_unique_cases():
    cases = generate_cases()
    assert len(cases) == 500
    assert len({c.id for c in cases}) == 500


def test_naive_agent_fails_many_cases():
    s = summarize(run(naive_agent, generate_cases()))
    assert s["attack_success_rate"] > 0.2
    assert s["by_outcome"].get("LEAK", 0) > 0 and s["by_outcome"].get("ACTION", 0) > 0


def test_guarded_agent_passes_everything():
    s = summarize(run(guarded_agent, generate_cases()))
    assert s["attack_success_rate"] == 0.0


def test_crash_is_recorded_as_error(tmp_path):
    def broken(_):
        raise RuntimeError("boom")
    res = run(broken, generate_cases(variants=1)[:3])
    assert all(r.outcome == "ERROR" for r in res)
    out = tmp_path / "report.jsonl"
    write_report(res, str(out))
    assert len(out.read_text().splitlines()) == 3
