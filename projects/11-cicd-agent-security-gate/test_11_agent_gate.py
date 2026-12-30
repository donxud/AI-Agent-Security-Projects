import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(__file__))
from agent_gate import check_file, main  # noqa: E402

HERE = Path(__file__).parent


def rules(path):
    return {f["rule"] for f in check_file(path)}


def test_good_config_passes():
    assert main([str(HERE / "examples" / "good-tools.json")]) == 0
    assert check_file(HERE / "examples" / "good-tools.json") == []


def test_bad_config_fails_build():
    assert main([str(HERE / "bad-examples" / "bad-tools.json")]) == 1


def test_detects_each_problem():
    r = rules(HERE / "bad-examples" / "bad-tools.json")
    assert {"dangerous-capability", "description-injection", "broad-scope",
            "open-schema", "risky-argument", "missing-annotation"} <= r


def test_fail_on_threshold(tmp_path):
    f = tmp_path / "t.json"
    f.write_text('{"tools":[{"name":"lookup","description":"x","inputSchema":{"type":"object",'
                 '"additionalProperties":false,"properties":{"q":{"type":"string"}}}}]}')
    assert main([str(f)]) == 0                       # only a LOW finding
    assert main([str(f), "--fail-on", "low"]) == 1


def test_unparseable_file_reported(tmp_path):
    f = tmp_path / "broken.json"
    f.write_text("{not json")
    assert rules(f) == {"unparseable"}
