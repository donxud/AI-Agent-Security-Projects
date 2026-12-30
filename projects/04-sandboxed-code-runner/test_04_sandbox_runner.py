import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(__file__))
from sandbox_runner import Limits, network_isolation_available, run_untrusted  # noqa: E402

pytestmark = pytest.mark.skipif(not sys.platform.startswith("linux"), reason="Linux rlimits required")


def test_normal_code_runs():
    r = run_untrusted("print(2 + 2)", Limits(network=True))
    assert r.status == "ok" and r.stdout.strip() == "4"


def test_infinite_loop_is_stopped():
    r = run_untrusted("while True: pass", Limits(wall_seconds=5, cpu_seconds=1, network=True))
    assert r.status in {"killed", "timeout"}


def test_memory_bomb_is_stopped():
    r = run_untrusted("x = bytearray(1024 * 1024 * 1024)", Limits(memory_mb=128, network=True))
    assert r.status == "killed" or (r.status == "error" and "MemoryError" in r.stderr)


def test_environment_is_empty():
    os.environ["SUPER_SECRET_TOKEN"] = "abc123"
    r = run_untrusted("import os; print(os.environ.get('SUPER_SECRET_TOKEN'))", Limits(network=True))
    assert r.stdout.strip() == "None"


def test_output_is_truncated():
    r = run_untrusted("print('A' * 200000)", Limits(output_bytes=1000, network=True))
    assert len(r.stdout) <= 1000


@pytest.mark.skipif(not network_isolation_available(), reason="unshare -rn not permitted here")
def test_network_blocked():
    code = ("import socket\ntry:\n    socket.create_connection(('1.1.1.1', 53), timeout=2); print('CONNECTED')\n"
            "except OSError as e:\n    print('BLOCKED')")
    assert run_untrusted(code).stdout.strip() == "BLOCKED"


def test_network_isolation_fail_closed(monkeypatch):
    import sandbox_runner
    monkeypatch.setattr(sandbox_runner, "network_isolation_available", lambda: False)
    result = run_untrusted("print('SHOULD_NOT_RUN')")
    assert result.status == "error" and "isolation unavailable" in result.stderr.lower()
    assert not result.stdout
