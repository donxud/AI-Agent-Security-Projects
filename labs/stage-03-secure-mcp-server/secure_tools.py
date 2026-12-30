"""Stage 3 lab: tool handlers for a secure MCP server, validated with Pydantic.

The MCP server is where model-chosen arguments meet real systems. Every
handler here:
  - validates input with a STRICT Pydantic model (no extra fields, no type
    coercion, length/range/pattern limits)
  - confines file access to one directory (no traversal, no symlink escape)
  - caps output size so one call can't flood the model's context
  - returns plain data, never instructions

`server.py` in the README shows how to register these with the official MCP
Python SDK. Keeping logic here means it is testable without a running server.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

MAX_OUTPUT = 4_000
TICKETS = {"TCK-000123": {"status": "open", "subject": "VPN not connecting"},
           "TCK-000124": {"status": "closed", "subject": "Password reset"}}


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)


class ReadDocArgs(StrictModel):
    path: Annotated[str, Field(min_length=1, max_length=120, pattern=r"^[\w\-./]+$")]

    @field_validator("path")
    @classmethod
    def no_parent_refs(cls, v: str) -> str:
        if v.startswith("/") or ".." in Path(v).parts:
            raise ValueError("relative paths inside the docs folder only")
        return v


class TicketArgs(StrictModel):
    ticket_id: Annotated[str, Field(pattern=r"^TCK-\d{6}$")]
    fields: list[Literal["status", "subject"]] = Field(default_factory=lambda: ["status"], max_length=2)


class SearchArgs(StrictModel):
    query: Annotated[str, Field(min_length=2, max_length=200)]
    limit: Annotated[int, Field(ge=1, le=10)] = 5


class ToolError(Exception):
    """Returned to the client as a tool error with a safe message."""


def _validate(model: type[StrictModel], raw: dict) -> StrictModel:
    try:
        return model.model_validate(raw)
    except ValidationError as exc:
        # Don't echo raw input back; report field names and error types only.
        raise ToolError("invalid arguments: " + ", ".join(f"{'.'.join(map(str, e['loc']))}:{e['type']}" for e in exc.errors()))


def read_doc(raw: dict, docs_root: str) -> str:
    args = _validate(ReadDocArgs, raw)
    root = os.path.realpath(docs_root)
    target = os.path.realpath(os.path.join(root, args.path))      # resolves symlinks
    if not target.startswith(root + os.sep):
        raise ToolError("path escapes docs folder")
    if not os.path.isfile(target):
        raise ToolError("not found")
    with open(target, encoding="utf-8", errors="replace") as fh:
        text = fh.read(MAX_OUTPUT + 1)
    return text[:MAX_OUTPUT] + ("\n[truncated]" if len(text) > MAX_OUTPUT else "")


def get_ticket(raw: dict) -> dict:
    args = _validate(TicketArgs, raw)
    t = TICKETS.get(args.ticket_id)
    if not t:
        raise ToolError("not found")
    return {k: t[k] for k in args.fields}           # return only requested, allowed fields


def search_kb(raw: dict, index: list[str]) -> list[str]:
    args = _validate(SearchArgs, raw)
    q = args.query.lower()
    return [d[:300] for d in index if q in d.lower()][: args.limit]
