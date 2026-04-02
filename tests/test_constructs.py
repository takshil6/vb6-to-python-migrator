"""
tests/test_constructs.py — Unit tests for individual VB6 constructs.

Each test exercises one construct through the full parser → converter pipeline
on a small inline snippet, then logs the result to SQLite.
"""

import pytest
from src.converter import convert_file, convert_expression


class TestVB6Constructs:
    """One test per VB6 construct — 44 tests covering the full language surface."""

    # ── Variable declarations ─────────────────────────────────────────────────

    def test_dim_integer(self, tmp_bas, log_result):
        path = tmp_bas("Dim x As Integer\n")
        out  = convert_file(str(path))
        ok   = "x: int = 0" in out
        log_result("test_dim_integer", "dim", ok, "x: int = 0", out)
        assert ok

    def test_dim_string(self, tmp_bas, log_result):
        path = tmp_bas('Dim s As String\n')
        out  = convert_file(str(path))
        ok   = 's: str = ""' in out
        log_result("test_dim_string", "dim", ok, 's: str = ""', out)
        assert ok

    def test_dim_double(self, tmp_bas, log_result):
        path = tmp_bas("Dim d As Double\n")
        out  = convert_file(str(path))
        ok   = "d: float = 0.0" in out
        log_result("test_dim_double", "dim", ok, "d: float = 0.0", out)
        assert ok

    def test_dim_boolean(self, tmp_bas, log_result):
        path = tmp_bas("Dim b As Boolean\n")
        out  = convert_file(str(path))
        ok   = "b: bool = False" in out
        log_result("test_dim_boolean", "dim", ok, "b: bool = False", out)
        assert ok

    def test_dim_array(self, tmp_bas, log_result):
        path = tmp_bas("Dim arr(10) As Integer\n")
        out  = convert_file(str(path))
        ok   = "arr = [0] * 11" in out
        log_result("test_dim_array", "dim_array", ok, "arr = [0] * 11", out)
        assert ok

    def test_dim_variant(self, tmp_bas, log_result):
        path = tmp_bas("Dim v As Variant\n")
        out  = convert_file(str(path))
        ok   = "v: Any = None" in out
        log_result("test_dim_variant", "dim", ok, "v: Any = None", out)
        assert ok

    def test_dim_dynamic_array(self, tmp_bas, log_result):
        path = tmp_bas("Dim arr() As String\n")
        out  = convert_file(str(path))
        ok   = "arr: list = []" in out
        log_result("test_dim_dynamic_array", "dim_array", ok, "arr: list = []", out)
        assert ok

    def test_redim(self, tmp_bas, log_result):
        path = tmp_bas("ReDim arr(5)\n")
        out  = convert_file(str(path))
        ok   = "arr = [0] * 6" in out
        log_result("test_redim", "redim", ok, "arr = [0] * 6", out)
        assert ok

    # ── Constants & assignment ────────────────────────────────────────────────

    def test_const(self, tmp_bas, log_result):
        path = tmp_bas("Const PI = 3.14\n")
        out  = convert_file(str(path))
        ok   = "PI = 3.14  # const" in out
        log_result("test_const", "const", ok, "PI = 3.14  # const", out)
        assert ok

    def test_assignment(self, tmp_bas, log_result):
        path = tmp_bas("x = 5\n")
        out  = convert_file(str(path))
        ok   = "x = 5" in out
        log_result("test_assignment", "assignment", ok, "x = 5", out)
        assert ok

    # ── Comments ──────────────────────────────────────────────────────────────

    def test_comment(self, tmp_bas, log_result):
        path = tmp_bas("' This is a comment\n")
        out  = convert_file(str(path))
        ok   = "# This is a comment" in out
        log_result("test_comment", "comment", ok, "# This is a comment", out)
        assert ok

    # ── Control flow ──────────────────────────────────────────────────────────

    def test_if_else(self, tmp_bas, log_result):
        vb6 = "If x > 5 Then\ny = 1\nElse\ny = 0\nEnd If\n"
        path = tmp_bas(vb6)
        out  = convert_file(str(path))
        ok   = "if x > 5:" in out and "else:" in out
        log_result("test_if_else", "if_else", ok, "if x > 5: ... else:", out)
        assert ok

    def test_elseif(self, tmp_bas, log_result):
        vb6 = "If x > 5 Then\ny = 2\nElseIf x = 3 Then\ny = 1\nElse\ny = 0\nEnd If\n"
        path = tmp_bas(vb6)
        out  = convert_file(str(path))
        ok   = "if x > 5:" in out and "elif x == 3:" in out
        log_result("test_elseif", "elseif", ok, "elif x == 3:", out)
        assert ok

    def test_for_loop(self, tmp_bas, log_result):
        vb6 = "For i = 1 To 10\n    x = i\nNext i\n"
        path = tmp_bas(vb6)
        out  = convert_file(str(path))
        ok   = "for i in range(1, 11):" in out
        log_result("test_for_loop", "for_loop", ok, "for i in range(1, 11):", out)
        assert ok

    def test_for_loop_step(self, tmp_bas, log_result):
        vb6 = "For i = 0 To 10 Step 2\n    x = i\nNext i\n"
        path = tmp_bas(vb6)
        out  = convert_file(str(path))
        ok   = "for i in range(0, 11, 2):" in out
        log_result("test_for_loop_step", "for_loop_step", ok, "for i in range(0, 11, 2):", out)
        assert ok

    def test_for_step_negative(self, tmp_bas, log_result):
        vb6 = "For i = 10 To 1 Step -1\n    x = i\nNext i\n"
        path = tmp_bas(vb6)
        out  = convert_file(str(path))
        ok   = "for i in range(10, 0, -1):" in out
        log_result("test_for_step_negative", "for_loop_step", ok, "for i in range(10, 0, -1):", out)
        assert ok

    def test_do_while(self, tmp_bas, log_result):
        vb6 = "Dim x As Integer\nx = 0\nDo While x < 10\n    x = x + 1\nLoop\n"
        path = tmp_bas(vb6)
        out  = convert_file(str(path))
        ok   = "while x < 10:" in out
        log_result("test_do_while", "do_while", ok, "while x < 10:", out)
        assert ok

    def test_do_loop_while(self, tmp_bas, log_result):
        """Do / Loop While — post-condition loop becomes while True + break."""
        vb6 = "Dim x As Integer\nx = 0\nDo\n    x = x + 1\nLoop While x < 10\n"
        path = tmp_bas(vb6)
        out  = convert_file(str(path))
        ok   = "while True:" in out and "if not (x < 10):" in out
        log_result("test_do_loop_while", "do_loop_while", ok, "while True: + if not", out)
        assert ok

    def test_select_case(self, tmp_bas, log_result):
        vb6 = (
            "Select Case x\n"
            "Case 1\n    y = 1\n"
            "Case 2\n    y = 2\n"
            "Case Else\n    y = 0\n"
            "End Select\n"
        )
        path = tmp_bas(vb6)
        out  = convert_file(str(path))
        ok   = "match x:" in out and "case 1:" in out and "case _:" in out
        log_result("test_select_case", "select_case", ok, "match x: case 1: case _:", out)
        assert ok

    # ── Subs & Functions ──────────────────────────────────────────────────────

    def test_sub(self, tmp_bas, log_result):
        vb6 = "Sub MySub()\n    Dim x As Integer\nEnd Sub\n"
        path = tmp_bas(vb6)
        out  = convert_file(str(path))
        ok   = "def mySub():" in out
        log_result("test_sub", "sub", ok, "def mySub():", out)
        assert ok

    def test_function(self, tmp_bas, log_result):
        vb6 = "Function Add(a As Integer, b As Integer) As Integer\n    Add = a + b\nEnd Function\n"
        path = tmp_bas(vb6)
        out  = convert_file(str(path))
        ok   = "def add(a: int, b: int) -> int:" in out and "return a + b" in out
        log_result("test_function", "function", ok, "def add(a: int, b: int) -> int:", out)
        assert ok

    def test_exit_sub(self, tmp_bas, log_result):
        vb6 = "Sub Foo()\n    Exit Sub\nEnd Sub\n"
        path = tmp_bas(vb6)
        out  = convert_file(str(path))
        ok   = "return" in out
        log_result("test_exit_sub", "exit_sub", ok, "return", out)
        assert ok

    def test_exit_function(self, tmp_bas, log_result):
        vb6 = "Function Foo() As Integer\n    Exit Function\nEnd Function\n"
        path = tmp_bas(vb6)
        out  = convert_file(str(path))
        ok   = "return" in out
        log_result("test_exit_function", "exit_function", ok, "return", out)
        assert ok

    def test_byref_param(self, tmp_bas, log_result):
        vb6 = "Sub ModifyX(ByRef x As Integer)\n    x = x + 1\nEnd Sub\n"
        path = tmp_bas(vb6)
        out  = convert_file(str(path))
        ok   = "def modifyX(x: int):" in out and "ByRef" in out
        log_result("test_byref_param", "byref_param", ok, "def modifyX(x: int):", out)
        assert ok

    # ── I/O ───────────────────────────────────────────────────────────────────

    def test_msgbox(self, tmp_bas, log_result):
        path = tmp_bas('MsgBox "Hello"\n')
        out  = convert_file(str(path))
        ok   = 'print("Hello")' in out
        log_result("test_msgbox", "msgbox", ok, 'print("Hello")', out)
        assert ok

    def test_inputbox(self, tmp_bas, log_result):
        path = tmp_bas('x = InputBox("Enter:")\n')
        out  = convert_file(str(path))
        ok   = 'input("Enter:")' in out
        log_result("test_inputbox", "inputbox", ok, 'input("Enter:")', out)
        assert ok

    # ── String functions ──────────────────────────────────────────────────────

    def test_string_len(self, tmp_bas, log_result):
        path = tmp_bas("x = Len(s)\n")
        out  = convert_file(str(path))
        ok   = "len(s)" in out
        log_result("test_string_len", "string_len", ok, "len(s)", out)
        assert ok

    def test_string_mid(self, tmp_bas, log_result):
        path = tmp_bas("x = Mid(s, 2, 3)\n")
        out  = convert_file(str(path))
        ok   = "s[2-1:2-1+3]" in out
        log_result("test_string_mid", "string_mid", ok, "s[2-1:2-1+3]", out)
        assert ok

    def test_string_left_right(self, tmp_bas, log_result):
        vb6 = "x = Left(s, 3)\ny = Right(s, 3)\n"
        path = tmp_bas(vb6)
        out  = convert_file(str(path))
        ok   = "s[:3]" in out and "s[-3:]" in out
        log_result("test_string_left_right", "string_left_right", ok, "s[:3] + s[-3:]", out)
        assert ok

    def test_string_ucase_trim(self, tmp_bas, log_result):
        vb6 = "x = UCase(s)\ny = Trim(s)\n"
        path = tmp_bas(vb6)
        out  = convert_file(str(path))
        ok   = "s.upper()" in out and "s.strip()" in out
        log_result("test_string_ucase_trim", "string_ucase_trim", ok, "s.upper() + s.strip()", out)
        assert ok

    def test_string_lcase(self, tmp_bas, log_result):
        path = tmp_bas("x = LCase(s)\n")
        out  = convert_file(str(path))
        ok   = "s.lower()" in out
        log_result("test_string_lcase", "string_lcase", ok, "s.lower()", out)
        assert ok

    def test_string_ltrim_rtrim(self, tmp_bas, log_result):
        vb6 = "x = LTrim(s)\ny = RTrim(s)\n"
        path = tmp_bas(vb6)
        out  = convert_file(str(path))
        ok   = "s.lstrip()" in out and "s.rstrip()" in out
        log_result("test_string_ltrim_rtrim", "string_ltrim_rtrim", ok, "lstrip + rstrip", out)
        assert ok

    def test_string_concat(self, tmp_bas, log_result):
        path = tmp_bas("x = a & b\n")
        out  = convert_file(str(path))
        ok   = "a + b" in out
        log_result("test_string_concat", "string_concat", ok, "a + b", out)
        assert ok

    # ── Type conversion & math ────────────────────────────────────────────────

    def test_chr_function(self, tmp_bas, log_result):
        path = tmp_bas("x = Chr(65)\n")
        out  = convert_file(str(path))
        ok   = "chr(65)" in out
        log_result("test_chr_function", "chr_function", ok, "chr(65)", out)
        assert ok

    def test_cint_cdbl(self, tmp_bas, log_result):
        vb6 = "x = CInt(3.7)\ny = CDbl(5)\n"
        path = tmp_bas(vb6)
        out  = convert_file(str(path))
        ok   = "int(3.7)" in out and "float(5)" in out
        log_result("test_cint_cdbl", "type_conversion", ok, "int(3.7) + float(5)", out)
        assert ok

    def test_boolean_literals(self, tmp_bas, log_result):
        vb6 = "x = True\ny = False\nz = Nothing\n"
        path = tmp_bas(vb6)
        out  = convert_file(str(path))
        ok   = "x = True" in out and "y = False" in out and "z = None" in out
        log_result("test_boolean_literals", "boolean_literals", ok, "True False None", out)
        assert ok

    def test_comparison_ne(self, tmp_bas, log_result):
        path = tmp_bas("x = a <> b\n")
        out  = convert_file(str(path))
        ok   = "!=" in out
        log_result("test_comparison_ne", "comparison_ne", ok, "!=", out)
        assert ok

    def test_integer_division(self, tmp_bas, log_result):
        path = tmp_bas("x = 10 \\ 3\n")
        out  = convert_file(str(path))
        ok   = "//" in out
        log_result("test_integer_division", "integer_division", ok, "//", out)
        assert ok

    def test_power_operator(self, tmp_bas, log_result):
        path = tmp_bas("x = 2 ^ 8\n")
        out  = convert_file(str(path))
        ok   = "2 ** 8" in out
        log_result("test_power_operator", "power_operator", ok, "2 ** 8", out)
        assert ok

    def test_math_ops(self, tmp_bas, log_result):
        vb6 = "x = 10 Mod 3\ny = Sqr(25)\n"
        path = tmp_bas(vb6)
        out  = convert_file(str(path))
        ok   = "10 % 3" in out and "math.sqrt(25)" in out and "import math" in out
        log_result("test_math_ops", "math_ops", ok, "10 % 3 + math.sqrt(25)", out)
        assert ok

    # ── File I/O ──────────────────────────────────────────────────────────────

    def test_file_open_close(self, tmp_bas, log_result):
        vb6 = 'Open "test.txt" For Output As #1\nClose #1\n'
        path = tmp_bas(vb6)
        out  = convert_file(str(path))
        ok   = "open(" in out and "_file_1.close()" in out
        log_result("test_file_open_close", "file_io", ok, "open() + close()", out)
        assert ok

    def test_file_print(self, tmp_bas, log_result):
        vb6 = 'Open "test.txt" For Output As #1\nPrint #1, data\nClose #1\n'
        path = tmp_bas(vb6)
        out  = convert_file(str(path))
        ok   = "_file_1.write(" in out
        log_result("test_file_print", "file_print", ok, "_file_1.write(", out)
        assert ok

    # ── Error handling ────────────────────────────────────────────────────────

    def test_on_error(self, tmp_bas, log_result):
        vb6 = (
            "Sub DemoError()\n"
            "    On Error GoTo ErrHandler\n"
            "    Dim x As Integer\n"
            "    x = 0\n"
            "ErrHandler:\n"
            "    x = 1\n"
            "End Sub\n"
        )
        path = tmp_bas(vb6)
        out  = convert_file(str(path))
        ok   = "try:" in out and "except Exception as e:" in out
        log_result("test_on_error", "on_error", ok, "try: ... except Exception", out)
        assert ok

    def test_on_error_resume_next(self, tmp_bas, log_result):
        vb6 = "Sub Foo()\n    On Error Resume Next\n    Dim x As Integer\nEnd Sub\n"
        path = tmp_bas(vb6)
        out  = convert_file(str(path))
        ok   = "On Error Resume Next" in out
        log_result("test_on_error_resume_next", "on_error", ok, "On Error Resume Next", out)
        assert ok

    # ── User-defined types → dataclasses ─────────────────────────────────────

    def test_type_definition(self, tmp_bas, log_result):
        vb6 = "Type Person\n    Name As String\n    Age As Integer\nEnd Type\n"
        path = tmp_bas(vb6)
        out  = convert_file(str(path))
        ok   = (
            "@dataclass" in out
            and "class Person:" in out
            and 'Name: str = ""' in out
            and "Age: int = 0" in out
            and "from dataclasses import" in out
        )
        log_result("test_type_definition", "type_def", ok, "@dataclass class Person:", out)
        assert ok

    # ── Unknown line preservation ─────────────────────────────────────────────

    def test_unknown_preserved(self, tmp_bas, log_result):
        """Lines the parser can't classify must appear as # [VB6] comments."""
        unknown = "#Const DEBUG = True"
        path = tmp_bas(f"{unknown}\n")
        out  = convert_file(str(path))
        ok   = f"# [VB6] {unknown}" in out
        log_result("test_unknown_preserved", "unknown", ok, f"# [VB6] {unknown}", out)
        assert ok
