"""
tests/test_converter.py — File-level integration tests.

Tests full .bas → Python 3 conversion using the sample files in samples/.
"""

import ast
import sys

import pytest

from src.converter import convert_file, HEADER
from src.parser import parse_file


class TestFileConversion:
    """End-to-end tests using the 15 sample .bas files."""

    # ── Parse / convert without errors ───────────────────────────────────────

    def test_all_samples_parse_without_error(self, samples_dir):
        """parse_file() must not raise for any sample — unknowns become nodes."""
        for bas_path in sorted(samples_dir.glob("*.bas")):
            try:
                nodes = parse_file(str(bas_path))
            except Exception as exc:
                pytest.fail(f"{bas_path.name} raised during parse_file(): {exc}")
            assert isinstance(nodes, list), f"{bas_path.name}: parse_file returned non-list"
            assert len(nodes) > 0, f"{bas_path.name}: got empty node list"

    def test_all_samples_convert_without_error(self, samples_dir):
        """convert_file() must not raise for any sample."""
        for bas_path in sorted(samples_dir.glob("*.bas")):
            try:
                result = convert_file(str(bas_path))
            except Exception as exc:
                pytest.fail(f"{bas_path.name} raised during convert_file(): {exc}")
            assert isinstance(result, str), f"{bas_path.name}: convert_file returned non-str"
            assert len(result) > 0, f"{bas_path.name}: got empty output"

    # ── hello.bas specific checks ─────────────────────────────────────────────

    def test_hello_output(self, samples_dir):
        """hello.bas must produce a print() call."""
        out = convert_file(str(samples_dir / "hello.bas"))
        assert "print(" in out, "Expected print() in hello.bas output"

    def test_hello_main_guard(self, samples_dir):
        """hello.bas defines Sub Main — output must include __main__ guard."""
        out = convert_file(str(samples_dir / "hello.bas"))
        assert 'if __name__ == "__main__":' in out
        assert "    main()" in out

    # ── Valid Python syntax ───────────────────────────────────────────────────

    def test_output_is_valid_python(self, samples_dir):
        """
        Every converted .py must be parseable by ast.parse().
        Validates syntax only — not runtime correctness.
        """
        failures = []
        for bas_path in sorted(samples_dir.glob("*.bas")):
            out = convert_file(str(bas_path))
            try:
                ast.parse(out)
            except SyntaxError as exc:
                failures.append(f"{bas_path.name}: {exc}")

        if failures:
            pytest.fail("SyntaxError in converted output:\n" + "\n".join(failures))

    # ── Output structure ──────────────────────────────────────────────────────

    def test_all_samples_have_header(self, samples_dir):
        """Every converted file must start with the standard header comment."""
        for bas_path in sorted(samples_dir.glob("*.bas")):
            out = convert_file(str(bas_path))
            assert out.startswith(HEADER), \
                f"{bas_path.name}: output missing standard header"

    def test_type_def_has_dataclass_import(self, samples_dir):
        """type_def.bas defines Type blocks — output must import dataclasses."""
        out = convert_file(str(samples_dir / "type_def.bas"))
        assert "from dataclasses import dataclass, field" in out

    def test_math_ops_has_math_import(self, samples_dir):
        """math_ops.bas uses Sqr() — output must import math."""
        out = convert_file(str(samples_dir / "math_ops.bas"))
        assert "import math" in out

    # ── Determinism ───────────────────────────────────────────────────────────

    def test_conversion_is_deterministic(self, samples_dir):
        """Same input must always produce identical output."""
        path = str(samples_dir / "hello.bas")
        assert convert_file(path) == convert_file(path)

    # ── No silent drops ───────────────────────────────────────────────────────

    def test_no_silent_drops(self, tmp_bas):
        """Unknown lines must not be silently dropped — they become # [VB6] comments."""
        unknown = "#Const DEBUG = True"
        path = tmp_bas(f"{unknown}\n")
        out  = convert_file(str(path))
        assert f"# [VB6] {unknown}" in out, \
            f"Unknown line not preserved in output:\n{out}"

    def test_unknown_nodes_become_comments(self, samples_dir, tmp_bas):
        """Every unknown node in any sample must appear as a comment in output."""
        for bas_path in sorted(samples_dir.glob("*.bas")):
            nodes = parse_file(str(bas_path))
            out   = convert_file(str(bas_path))
            for node in nodes:
                if node["type"] == "unknown":
                    text = node.get("text", node.get("raw", "")).strip()
                    if text:
                        assert text in out, \
                            f"{bas_path.name}: unknown line '{text}' not found in output"

    # ── Output line count ─────────────────────────────────────────────────────

    def test_conversion_count_reasonable(self, samples_dir):
        """Converted output should contain meaningful content (not just a header)."""
        for bas_path in sorted(samples_dir.glob("*.bas")):
            out   = convert_file(str(bas_path))
            lines = [l for l in out.splitlines() if l.strip()]
            assert len(lines) >= 3, \
                f"{bas_path.name}: suspiciously short output ({len(lines)} non-blank lines)"

    # ── SQLite logging ────────────────────────────────────────────────────────

    def test_sqlite_logging(self, tmp_bas):
        """log_migration() must record a success entry that shows up in summary."""
        from src.db import init_db, log_migration, get_migration_summary

        init_db()
        path = tmp_bas("Sub Main()\n    Dim x As Integer\nEnd Sub\n")
        convert_file(str(path))          # convert (does not auto-log)
        log_migration(str(path), "success")

        summary = get_migration_summary()
        assert summary["success"] >= 1, "Expected at least one success record in DB"
        assert summary["total"]   >= 1
