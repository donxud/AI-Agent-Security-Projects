# 04 · Sandboxed Code Runner

> Run agent-generated code in isolation with strict CPU, memory, time and network limits.

**Difficulty:** ★★★ · **Time:** 2 weekends · **Maps to:** OWASP LLM10 Improper Output Handling · Agentic ASI05 Unexpected Code Execution

## Why it matters
"Code interpreter" agents run whatever the model writes. A prompt injection becomes remote code execution on your host. Treat every generated script as hostile and assume it will try to read secrets, call out to the internet, or eat all your CPU.

## Architecture

```mermaid
flowchart TD
    A["Agent writes code"] --> V["Static checks<br/>(Project 12)"]
    V --> L1["Layer 1: process limits<br/>timeout, rlimits, empty env,<br/>temp dir, no stdin"]
    L1 --> L2["Layer 2: isolation<br/>container / gVisor / microVM<br/>no network, read-only root,<br/>no capabilities"]
    L2 --> O["Truncated stdout/stderr<br/>back to agent"]
    L2 -.-x H["Host files, secrets,<br/>network"]
```

## Run the starter (Linux)

```bash
cd projects/04-sandboxed-code-runner
python -m pytest -q
```

`sandbox_runner.py` gives Layer 1: separate process, wall-clock timeout, CPU/memory/file-size/open-file/process limits, empty environment, isolated interpreter, throwaway directory, output cap. With `network=False` (the default), the starter **refuses to run if `unshare -rn` is unavailable**. For trusted unit-test examples only, `Limits(network=True)` permits execution without that isolation. Do NOT pass attacker/model-generated code under this override. OS rlimits and namespaces are still not sufficient isolation for hostile code; deploy a hardened container/microVM first.

## Build it: step by step
1. **Run the tests** and read why each limit exists (infinite loop, memory bomb, env theft, output flood).
2. **Add Layer 2 with Docker:**
   ```bash
   docker run --rm --network none --read-only --tmpfs /tmp:size=16m \
     --cap-drop ALL --security-opt no-new-privileges --pids-limit 64 \
     --memory 256m --cpus 0.5 --user 65534:65534 -v "$PWD/main.py:/code/main.py:ro" python:3.13-slim python /code/main.py
   ```
3. **Harden further** with gVisor (`--runtime=runsc`) or Firecracker microVMs for strong isolation, or nsjail for lightweight jails.
4. **Pre-warm a pool** of sandboxes so each run starts in under a second.
5. **Allow packages safely:** a pre-built image with approved libraries; no `pip install` at run time.
6. **Write an escape test suite:** read `/etc/shadow`, open sockets, fork bomb, write outside `/tmp`, read the host's env. All must fail.
7. **Log** code hash, limits, exit status and duration to Project 10.

## Acceptance tests
- [ ] Infinite loops stopped within the time limit
- [ ] Memory and fork bombs fail without affecting the host
- [ ] No network egress (DNS included)
- [ ] No host environment variables or files visible
- [ ] Every run is destroyed afterwards (no state between runs)

## Stretch goals
- Optional egress through an allowlisted proxy for specific APIs only.
- Seccomp profile that blocks `ptrace`, `mount` and raw sockets.
- File uploads: mount one input file read-only and return one output file.

## Study these
gVisor, Firecracker, nsjail, Docker security options, Linux namespaces and cgroups.

## Example future resume bullet (only after implementing and measuring)
> Built a two-layer sandbox for LLM-generated code (rlimits + gVisor container, no network, read-only root); passed a 20-case escape test suite with sub-second warm start.

**Pitfall:** rlimits and timeouts alone are *not* a security boundary. Always add Layer 2 before running untrusted code.

**Sandbox caveat:** On timeout the starter sends SIGKILL to its process group, but **this is not a complete process-tree or output/memory containment mechanism** (a descendant can escape the group). Captured output may grow in memory before it is truncated. Do not run untrusted code until host-level containment, streaming output limits, and cgroup-based process cleanup are implemented and tested.
