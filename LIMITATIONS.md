# Known Limitations

Every project and lab here is an **educational prototype**. The tests check narrow learning behavior only. They are not evidence of security, isolation or compliance. Read this page before using any code.

| Area | Limitation | What a real system would need |
|---|---|---|
| **Project 04 sandbox** | Not a security boundary. Uses rlimits and an optional network namespace; refuses to run if network isolation is unavailable. A child process can leave the process group, and output is buffered in memory before truncation. | Hardened container or microVM (gVisor, Firecracker), cgroups, seccomp, read-only filesystem, streaming output limits. **Never run hostile or model-generated code with the starter alone.** |
| **Project 03 MCP proxy** | Checks `tools/call` only. Other MCP methods pass through. No transport authentication, server identity check or shared rate limiting. | Authorization for every method, authenticated transport, verified server identity, schema validation, distributed rate limits. |
| **Project 07 approval gate** | Approver names are plain strings; approvals live in memory. | Authenticated approvers (SSO), persistent records, enforcement at the execution boundary. |
| **Project 10 audit log** | Tamper detection depends on keeping the HMAC key secret. Deleting the last entries is only detectable with an external anchor. No concurrent writers, key rotation or redaction. | Protected keys (HSM/KMS), external anchoring, write-once storage, rotation. |
| **Projects 01, 05, 09, 14** | Regex and heuristic detection. All can be bypassed. | Layered controls; detection is never the only defense. |
| **Lab 5 privacy** | Privacy budget is per in-memory object; sensitivity and authorization are not enforced. | Persisted per-analyst budgets, a reviewed DP library, access control. |
| **Project 11 CI gate** | CI checks only the demo examples. | Run the gate on every changed tool manifest, plus code review. |
| **Project 02 / Lab 2 numbers** | Results come from mock targets. | Measure against your own lab agent; label results as offline simulation. |

## How to describe this work
- Call results **offline simulation results** and give the fixture, method and sample size.
- The resume bullets in project READMEs are **templates** for after you build and measure something. Don't claim them before then.
- Don't describe any prototype as deployed, production-grade, certified or independently assessed.

See also [DISCLAIMER.md](DISCLAIMER.md) and [SECURITY.md](SECURITY.md).
