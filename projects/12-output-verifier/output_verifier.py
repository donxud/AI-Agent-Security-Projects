"""Project 12 starter: validate agent-generated SQL and shell BEFORE execution.

SQL: two layers.
  1. Static check: one statement, SELECT/WITH only, table allowlist, row limit.
  2. Engine enforcement: SQLite's authorizer callback denies anything that
     isn't a read of an allowed table, even if the static check is fooled.
     (In Postgres/MySQL, the equivalent is a read-only DB role with grants on
     specific views only.)

Shell: parse with shlex, refuse metacharacters, allowlist binaries and
per-command flags, keep paths inside a workspace. Run the result WITHOUT a
shell (subprocess list form), ideally inside Project 04's sandbox.
"""
from __future__ import annotations

import os
import re
import shlex
import sqlite3
from dataclasses import dataclass


@dataclass
class Check:
    ok: bool
    reason: str
    normalized: str = ""


# ---------------------------------------------------------------- SQL
def check_sql(sql: str, allowed_tables: set[str], max_rows: int = 100) -> Check:
    s = sql.strip().rstrip(";").strip()
    if not s:
        return Check(False, "empty")
    if re.search(r"--|/\*", s):
        return Check(False, "comments not allowed")
    if ";" in s:
        return Check(False, "multiple statements")
    if not re.match(r"(?is)^(select|with)\b", s):
        return Check(False, "only SELECT/WITH allowed")
    if re.search(r"(?i)\b(insert|update|delete|drop|alter|create|replace|attach|detach|pragma|vacuum|grant|load_extension)\b", s):
        return Check(False, "write/DDL keyword present")
    cte_names = {m.lower() for m in re.findall(r"(?i)(?:\bwith|,)\s*(\w+)\s+as\s*\(", s)}
    tables = {t.lower() for t in re.findall(r"(?i)\b(?:from|join)\s+([A-Za-z_][\w.]*)", s)} - cte_names
    bad = tables - {t.lower() for t in allowed_tables}
    if bad:
        return Check(False, f"table(s) not allowed: {sorted(bad)}")
    if not re.search(r"(?i)\blimit\s+\d+\s*$", s):
        s = f"{s} LIMIT {max_rows}"
    return Check(True, "ok", s)


def run_readonly_sql(conn: sqlite3.Connection, sql: str, allowed_tables: set[str], max_rows: int = 100):
    chk = check_sql(sql, allowed_tables, max_rows)
    if not chk.ok:
        raise PermissionError(chk.reason)
    allowed = {t.lower() for t in allowed_tables}

    def authorizer(action, arg1, arg2, dbname, source):
        if action == sqlite3.SQLITE_SELECT:
            return sqlite3.SQLITE_OK
        if action == sqlite3.SQLITE_READ:
            return sqlite3.SQLITE_OK if (arg1 or "").lower() in allowed else sqlite3.SQLITE_DENY
        if action == sqlite3.SQLITE_FUNCTION and (arg2 or "").lower() in {"load_extension", "readfile", "writefile"}:
            return sqlite3.SQLITE_DENY
        if action == sqlite3.SQLITE_FUNCTION:
            return sqlite3.SQLITE_OK
        return sqlite3.SQLITE_DENY

    conn.set_authorizer(authorizer)
    try:
        return conn.execute(chk.normalized).fetchmany(max_rows)
    finally:
        conn.set_authorizer(None)


# ---------------------------------------------------------------- Shell
SHELL_META = re.compile(r"[;&|`$<>\\\n(){}*?~!]")
ALLOWED_COMMANDS = {
    "ls": {"-l", "-a", "-la", "-h"},
    "cat": set(),
    "head": {"-n"},
    "grep": {"-i", "-n", "-r", "-c"},
    "wc": {"-l", "-w"},
    "git": {"--oneline", "-n", "--stat"},
}
SUBCOMMANDS = {"git": {"status", "log", "diff", "show"}}   # first argument must be one of these


def check_shell(cmd: str, workspace: str) -> Check:
    if SHELL_META.search(cmd):
        return Check(False, "shell metacharacters not allowed")
    try:
        argv = shlex.split(cmd)
    except ValueError as exc:
        return Check(False, f"parse error: {exc}")
    if not argv:
        return Check(False, "empty")
    prog, args = argv[0], argv[1:]
    if prog not in ALLOWED_COMMANDS:
        return Check(False, f"command '{prog}' not allowed")
    if prog in SUBCOMMANDS:
        if not args or args[0] not in SUBCOMMANDS[prog]:
            return Check(False, f"{prog} subcommand not allowed")
        args = args[1:]
    ws = os.path.realpath(workspace)
    for a in args:
        if a.startswith("-"):
            if a not in ALLOWED_COMMANDS[prog]:
                return Check(False, f"flag '{a}' not allowed for {prog}")
            continue
        if a.isdigit():
            continue
        path = os.path.realpath(os.path.join(ws, a))
        if not (path == ws or path.startswith(ws + os.sep)):
            return Check(False, f"path '{a}' escapes workspace")
    return Check(True, "ok", shlex.join(argv))
