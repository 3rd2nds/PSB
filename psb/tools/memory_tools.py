"""
PSB Database Helpers — shared low-level SQL functions.

Every tool that touches the database imports query_db / execute_db from here.
The default database path is resolved once at import time from psb.config and
exposed as _DB_PATH so callers can reference it without re-reading config.

Usage:
    from psb.tools.memory_tools import _DB_PATH, query_db, execute_db
"""

import sqlite3
import pathlib

from psb.config import config

# Resolve once at import time so every caller shares the same Path object.
_DB_PATH: pathlib.Path = pathlib.Path(config.db_path).resolve()


def query_db(
    sql: str,
    params: tuple = (),
    db_path: pathlib.Path | str | None = None,
) -> list[dict]:
    """Run a SELECT and return rows as a list of dicts.

    Use parameter placeholders (``?``) instead of string formatting to stay
    safe from SQL injection::

        query_db("SELECT * FROM items WHERE type = 'goal' AND status = ?", ("active",))
    """
    path = pathlib.Path(db_path) if db_path else _DB_PATH
    if not path.exists():
        raise FileNotFoundError(
            f"Database not found at {path}. Run 'psb init' first."
        )
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    try:
        return [dict(r) for r in conn.execute(sql, params).fetchall()]
    finally:
        conn.close()


def execute_db(
    sql: str,
    params: tuple = (),
    db_path: pathlib.Path | str | None = None,
) -> int:
    """Run an INSERT, UPDATE, or DELETE. Returns ``lastrowid`` (0 for non-inserts)."""
    path = pathlib.Path(db_path) if db_path else _DB_PATH
    if not path.exists():
        raise FileNotFoundError(
            f"Database not found at {path}. Run 'psb init' first."
        )
    conn = sqlite3.connect(path)
    try:
        cursor = conn.execute(sql, params)
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()
