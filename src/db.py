"""
src/db.py — SQLite persistence layer

Manages two tables:
  - migrations: tracks per-file migration status and errors
  - test_results: stores regression test pass/fail with output hashes

Database file: results.db in project root (next to main.py).
"""

import datetime
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "results.db"


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Create tables if they don't already exist."""
    with _connect() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS migrations (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                source_file TEXT    NOT NULL,
                status      TEXT    NOT NULL,   -- 'success' | 'partial' | 'failed'
                timestamp   TEXT    NOT NULL,
                error_msg   TEXT
            );

            CREATE TABLE IF NOT EXISTS test_results (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                test_name       TEXT    NOT NULL,
                construct_type  TEXT    NOT NULL,
                passed          INTEGER NOT NULL,   -- 1 = pass, 0 = fail
                expected_hash   TEXT,
                actual_hash     TEXT,
                timestamp       TEXT    NOT NULL
            );
        """)


def log_migration(source_file: str, status: str, error_msg: str = None) -> None:
    """Insert a migration record for a single source file."""
    with _connect() as conn:
        conn.execute(
            "INSERT INTO migrations (source_file, status, timestamp, error_msg) VALUES (?, ?, ?, ?)",
            (source_file, status, datetime.datetime.now(datetime.timezone.utc).isoformat(), error_msg),
        )


def log_test_result(
    test_name: str,
    construct_type: str,
    passed: bool,
    expected_hash: str,
    actual_hash: str,
) -> None:
    """Insert a regression test result."""
    with _connect() as conn:
        conn.execute(
            """INSERT INTO test_results
               (test_name, construct_type, passed, expected_hash, actual_hash, timestamp)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (
                test_name,
                construct_type,
                int(passed),
                expected_hash,
                actual_hash,
                datetime.datetime.now(datetime.timezone.utc).isoformat(),
            ),
        )


def get_migration_summary() -> dict:
    """Return counts grouped by status: {'success': N, 'partial': N, 'failed': N, 'total': N}."""
    with _connect() as conn:
        rows = conn.execute(
            "SELECT status, COUNT(*) AS cnt FROM migrations GROUP BY status"
        ).fetchall()

    summary = {"success": 0, "partial": 0, "failed": 0}
    for row in rows:
        summary[row["status"]] = row["cnt"]
    summary["total"] = sum(summary.values())
    return summary


def get_test_summary() -> dict:
    """Return pass/fail counts: {'passed': N, 'failed': N, 'total': N}."""
    with _connect() as conn:
        row = conn.execute(
            "SELECT SUM(passed) AS passed, COUNT(*) - SUM(passed) AS failed, COUNT(*) AS total FROM test_results"
        ).fetchone()

    return {
        "passed": row["passed"] or 0,
        "failed": row["failed"] or 0,
        "total": row["total"] or 0,
    }
