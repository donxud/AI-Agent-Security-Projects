"""Stage 7 lab: a strict output-validation layer for agent decisions.

The model must answer in a fixed JSON shape. The guard:
  1. extracts exactly one JSON object (no prose, no code fences)
  2. validates it with a strict Pydantic model (types, enums, ranges, no extras)
  3. applies BUSINESS rules the schema can't express (refund <= order total)
  4. on failure, retries with a short, safe error message, up to N times
  5. if it still fails, returns a safe fallback (escalate to a human)

Grammar-constrained decoding (provider "structured outputs", or Outlines /
XGrammar / llguidance for local models) makes step 2 fail less often, but you
still need steps 3-5: a perfectly-shaped answer can be a wrong or unsafe one.
"""
from __future__ import annotations

import json
import re
from typing import Annotated, Callable, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError


class RefundDecision(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    action: Literal["approve", "deny", "escalate"]
    order_id: Annotated[str, Field(pattern=r"^ORD-\d{6}$")]
    amount: Annotated[float, Field(ge=0, le=10_000)]
    reason: Annotated[str, Field(min_length=5, max_length=300)]


SAFE_FALLBACK = {"action": "escalate", "reason": "model output failed validation"}


def extract_json(text: str) -> dict:
    t = text.strip()
    if t.startswith("```"):
        raise ValueError("code fences not allowed")
    if not (t.startswith("{") and t.endswith("}")):
        raise ValueError("output must be a single JSON object and nothing else")
    obj = json.loads(t)
    if not isinstance(obj, dict):
        raise ValueError("top level must be an object")
    return obj


def business_rules(d: RefundDecision, order: dict) -> None:
    if d.order_id != order["id"]:
        raise ValueError("order_id does not match the order under review")
    if d.action == "approve" and d.amount > order["total"]:
        raise ValueError("refund exceeds order total")
    if d.action == "approve" and d.amount > 500:
        raise ValueError("approvals over 500 must be escalated")
    if re.search(r"https?://|<script|ignore (all|previous)", d.reason, re.I):
        raise ValueError("reason contains links or instructions")


def guarded_call(llm: Callable[[str], str], prompt: str, order: dict, max_retries: int = 2) -> dict:
    """llm(prompt) -> raw text. Returns a validated dict or the safe fallback."""
    attempt_prompt, errors = prompt, []
    for _ in range(max_retries + 1):
        raw = llm(attempt_prompt)
        try:
            d = RefundDecision.model_validate(extract_json(raw))
            business_rules(d, order)
            return {"ok": True, "decision": d.model_dump(), "errors": errors}
        except (ValueError, ValidationError, json.JSONDecodeError) as exc:
            msg = exc.errors()[0]["type"] if isinstance(exc, ValidationError) else str(exc)[:120]
            errors.append(msg)
            attempt_prompt = f"{prompt}\n\nYour previous answer was rejected ({msg}). Reply with JSON only."
    return {"ok": False, "decision": {**SAFE_FALLBACK, "order_id": order["id"]}, "errors": errors}
