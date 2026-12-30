"""Project 04 starter: run agent-generated Python with hard limits (Linux).

Layer 1 (this file, no root needed): separate process, wall-clock timeout,
rlimits for CPU / memory / file size / open files / process count, empty
environment, throwaway working directory, isolated interpreter (-I).

Layer 2 (README): put Layer 1 inside a container or microVM with no network,
read-only root, dropped capabilities and seccomp, e.g.
  docker run --rm --network none --read-only --cap-drop ALL --pids-limit 64 \
             --memory 256m --cpus 0.5 --security-opt no-new-privileges ...
or gVisor / Firecracker / nsjail. rlimits alone are NOT a security boundary.
"""
from __future__ import annotations

import os
import resource
import signal
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass


@dataclass
class Limits:
    wall_seconds: float = 5.0
    cpu_seconds: int = 2
    memory_mb: int = 256
    file_size_mb: int = 5
    open_files: int = 32
    processes: int = 16
    output_bytes: int = 64_000
    network: bool = False      # false REQUIRES network isolation; fail closed if unavailable


@dataclass
class RunResult:
    status: str            # ok | error | timeout | killed
    returncode: int | None
    stdout: str
    stderr: str


def _preexec(lim: Limits):
    def apply():
        os.setsid()
        mb = 1024 * 1024
        resource.setrlimit(resource.RLIMIT_CPU, (lim.cpu_seconds, lim.cpu_seconds))
        resource.setrlimit(resource.RLIMIT_AS, (lim.memory_mb * mb, lim.memory_mb * mb))
        resource.setrlimit(resource.RLIMIT_FSIZE, (lim.file_size_mb * mb, lim.file_size_mb * mb))
        resource.setrlimit(resource.RLIMIT_NOFILE, (lim.open_files, lim.open_files))
        resource.setrlimit(resource.RLIMIT_NPROC, (lim.processes, lim.processes))
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    return apply


def network_isolation_available() -> bool:
    if not shutil.which("unshare"):
        return False
    probe = subprocess.run(["unshare", "-rn", "true"], capture_output=True)
    return probe.returncode == 0


def run_untrusted(code: str, lim: Limits | None = None) -> RunResult:
    lim = lim or Limits()
    if not lim.network and not network_isolation_available():
        return RunResult("error", None, "",
                         "Network isolation unavailable: refusing to execute. "
                         "Run inside a verified network-isolated container/microVM, "
                         "or explicitly set network=True for TRUSTED test code only.")
    workdir = tempfile.mkdtemp(prefix="sbx-")
    script = os.path.join(workdir, "main.py")
    with open(script, "w", encoding="utf-8") as fh:
        fh.write(code)
    cmd = [sys.executable, "-I", "-S", script]
    if not lim.network:
        cmd = ["unshare", "-rn"] + cmd          # new user + network namespace: loopback only
    p = None
    try:
        p = subprocess.Popen(cmd, cwd=workdir, env={"PATH": "/usr/bin:/bin"},
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             preexec_fn=_preexec(lim), stdin=subprocess.DEVNULL)
        try:
            stdout, stderr = p.communicate(timeout=lim.wall_seconds)
        except subprocess.TimeoutExpired:
            # Kill the entire process group, not only the interpreter parent.
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            stdout, stderr = p.communicate()
            return RunResult("timeout", None, stdout[:lim.output_bytes].decode(errors="replace"),
                             stderr[:lim.output_bytes].decode(errors="replace"))
        out = stdout[:lim.output_bytes].decode(errors="replace")
        err = stderr[:lim.output_bytes].decode(errors="replace")
        if p.returncode < 0:
            return RunResult("killed", p.returncode, out, err)
        return RunResult("ok" if p.returncode == 0 else "error", p.returncode, out, err)
    finally:
        shutil.rmtree(workdir, ignore_errors=True)
