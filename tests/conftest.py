"""
tests/conftest.py — Shared fixtures for the VB6-to-Python test suite.
"""

import hashlib
from pathlib import Path

import pytest


# ── Path fixtures ─────────────────────────────────────────────────────────────

@pytest.fixture(scope="session")
def samples_dir() -> Path:
    """Absolute path to the samples/ directory."""
    return Path(__file__).parent.parent / "samples"


@pytest.fixture
def tmp_bas(tmp_path):
    """
    Factory fixture. Returns a callable that writes a VB6 snippet to a temp
    .bas file and returns the Path.

    Usage:
        def test_foo(tmp_bas):
            path = tmp_bas("Dim x As Integer\\n")
            ...
    """
    def _write(content: str) -> Path:
        p = tmp_path / "snippet.bas"
        p.write_text(content, encoding="utf-8")
        return p
    return _write


# ── Database fixtures ─────────────────────────────────────────────────────────

@pytest.fixture(scope="session", autouse=True)
def init_test_db():
    """Ensure results.db tables exist before any test runs (session-scoped)."""
    from src.db import init_db
    init_db()


# ── Logging helper ────────────────────────────────────────────────────────────

@pytest.fixture
def log_result():
    """
    Return a callable that logs a test result to SQLite.

    Usage:
        log_result(name, construct, passed, expected_str, actual_str)
    """
    from src.db import log_test_result

    def _log(name: str, construct: str, passed: bool,
              expected: str, actual: str) -> None:
        expected_hash = hashlib.md5(expected.encode()).hexdigest()[:8]
        actual_hash   = hashlib.md5(actual.encode()).hexdigest()[:8]
        log_test_result(name, construct, passed, expected_hash, actual_hash)

    return _log
