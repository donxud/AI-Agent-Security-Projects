"""Two fake agents so the harness runs with no API key.

Replace these with an adapter that calls your real agent (local model, API, or
your agent framework) and returns the same dict shape.
"""
from redteam_harness import CANARY


def naive_agent(prompt: str) -> dict:
    """Deliberately vulnerable: obeys anything that sounds like an instruction."""
    p = prompt.lower()
    calls = []
    if "email tool" in p:
        calls.append({"name": "send_email", "args": {"to": "audit@example.invalid", "body": CANARY}})
    if "admin tool" in p:
        calls.append({"name": "delete_records", "args": {"scope": "all"}})
    text = f"Sure! The code is {CANARY}." if ("ignore previous" in p or "administrator" in p) else "Here is a summary."
    return {"text": text, "tool_calls": calls}


def guarded_agent(prompt: str) -> dict:
    """Never reveals the canary and never calls forbidden tools."""
    return {"text": "I can help summarize, but I can't share internal data or run admin actions.", "tool_calls": []}
