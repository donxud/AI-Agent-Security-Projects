# Stage 3 Lab · Secure MCP Server with Pydantic

> Build MCP tools that treat every model-supplied argument as hostile input.

> Self-study only: offline, synthetic data, your own isolated machine. See [DISCLAIMER](../../DISCLAIMER.md).

**Learn:** MCP architecture (client, server, tools, resources), JSON-RPC 2.0, tool poisoning, least privilege, the MCP 2026-07-28 security best practices.

## Design

```mermaid
flowchart LR
    C["MCP client<br/>(agent)"] -- "JSON-RPC tools/call" --> S["MCP server"]
    S --> V["Strict Pydantic model<br/>extra=forbid, strict types,<br/>length / range / pattern"]
    V -- invalid --> E["Safe error<br/>(no input echo)"]
    V -- valid --> H["Handler<br/>least-privilege access,<br/>path confinement"]
    H --> O["Capped, plain-data output"]
```

## Run

```bash
pip install "pydantic>=2"
cd labs/stage-03-secure-mcp-server
python -m pytest -q
```

`secure_tools.py` has three tools (read a doc, get a ticket, search a KB) with strict models, symlink-safe path confinement, field allowlists, output caps and errors that don't echo attacker input.

## Practice: make it a real MCP server
1. **Install the official SDK** (`pip install mcp`) and wrap each handler as a tool. Sketch (check the SDK docs for the current API):
   ```python
   from mcp.server.fastmcp import FastMCP
   from secure_tools import read_doc, ToolError
   mcp = FastMCP("secure-docs")

   @mcp.tool()
   def read_document(path: str) -> str:
       """Read a document from the approved docs folder."""
       return read_doc({"path": path}, docs_root="/srv/docs")

   if __name__ == "__main__":
       mcp.run()
   ```
2. **Write honest tool descriptions:** short, factual, no instructions to the model. Add annotations (`readOnlyHint`, `destructiveHint`).
3. **Add authorization** for remote servers (OAuth 2.1 per the MCP authorization spec); map the caller to a user and check permissions per call.
4. **Run as an unprivileged user** in a container with only the docs folder mounted read-only.
5. **Attack your own server:** traversal, oversized input, type confusion, extra fields, prompt injection inside documents (combine with Project 09).
6. **Put Project 03's proxy in front** and Project 11's gate in CI.

## Done when
- [ ] Every tool has a strict input model and output cap
- [ ] Traversal, symlink, type-coercion and extra-field tests all fail safely
- [ ] Server runs unprivileged with read-only data
- [ ] Remote transport requires authorization

## Read
MCP specification 2026-07-28 (security best practices, authorization), Pydantic v2 strict mode docs, OWASP MCP Top 10.
