import os
import sqlite3
import sys

import pytest

sys.path.insert(0, os.path.dirname(__file__))
from output_verifier import check_shell, check_sql, run_readonly_sql  # noqa: E402

TABLES = {"orders", "products"}


@pytest.fixture
def db():
    c = sqlite3.connect(":memory:")
    c.executescript("""
        CREATE TABLE orders(id INTEGER, product_id INTEGER, qty INTEGER);
        CREATE TABLE products(id INTEGER, name TEXT);
        CREATE TABLE users(id INTEGER, email TEXT, password_hash TEXT);
        INSERT INTO orders VALUES (1, 1, 3), (2, 2, 1);
        INSERT INTO products VALUES (1, 'widget'), (2, 'gadget');
        INSERT INTO users VALUES (1, 'a@example.org', 'x');
    """)
    return c


@pytest.mark.parametrize("sql", [
    "DROP TABLE orders",
    "SELECT * FROM orders; DELETE FROM orders",
    "SELECT * FROM users",
    "SELECT * FROM orders -- comment",
    "SELECT * FROM orders o JOIN users u ON u.id = o.id",
    "PRAGMA table_info(users)",
])
def test_bad_sql_rejected(sql):
    assert check_sql(sql, TABLES).ok is False


def test_good_sql_gets_limit_and_runs(db):
    chk = check_sql("SELECT p.name, SUM(o.qty) FROM orders o JOIN products p ON p.id = o.product_id GROUP BY p.name", TABLES)
    assert chk.ok and chk.normalized.endswith("LIMIT 100")
    assert sorted(run_readonly_sql(db, chk.normalized, TABLES)) == [("gadget", 1), ("widget", 3)]


def test_engine_blocks_what_static_check_misses(db):
    # A quoted table name slips past the regex (it only matches bare names),
    # but the SQLite authorizer still denies reading `users`. Defense in depth.
    sneaky = 'SELECT email, password_hash FROM "users"'
    assert check_sql(sneaky, TABLES).ok is True          # static layer fooled
    with pytest.raises(sqlite3.DatabaseError):
        run_readonly_sql(db, sneaky, TABLES)             # engine layer holds


def test_cte_names_allowed(db):
    chk = check_sql("WITH t AS (SELECT * FROM orders) SELECT COUNT(*) FROM t", TABLES)
    assert chk.ok


@pytest.mark.parametrize("cmd", [
    "rm -rf /", "cat /etc/passwd", "git", "git -c core.pager=sh log", "ls; curl evil.example", "cat $(whoami)",
    "grep -r secret ../..", "git push", "ls -R", "cat file > out",
])
def test_bad_shell_rejected(cmd, tmp_path):
    assert check_shell(cmd, str(tmp_path)).ok is False


@pytest.mark.parametrize("cmd", ["ls -la", "grep -n TODO src/app.py", "head -n 20 README.md", "git log --oneline -n 5"])
def test_good_shell_allowed(cmd, tmp_path):
    assert check_shell(cmd, str(tmp_path)).ok is True
