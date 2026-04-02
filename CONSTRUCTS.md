# Supported VB6 Constructs Reference

This document maps every VB6 language construct handled by the migrator to its Python 3 equivalent, with examples and known edge cases.

---

## Variables & Constants

### Variable Declaration (`Dim`)

| VB6 | Python 3 |
|-----|----------|
| `Dim x As Integer` | `x: int = 0` |
| `Dim s As String` | `s: str = ""` |
| `Dim flag As Boolean` | `flag: bool = False` |
| `Dim v As Variant` | `v: Any = None` |
| `Dim p As Person` | `p: Any = None` *(user-defined type — see Types)* |

**Edge cases:**
- `Dim arr(10) As Integer` → `arr = [0] * 11` — VB6 arrays are **0-to-N inclusive**, so size is N+1
- `Dim arr() As String` → `arr: list = []` — dynamic array (ReDim later)
- User-defined types not in `VB6_TYPE_MAP` fall back to `Any`

---

### `ReDim`

| VB6 | Python 3 |
|-----|----------|
| `ReDim arr(n)` | `arr = [0] * (n + 1)` |
| `ReDim Preserve arr(n)` | `arr = [0] * (n + 1)` *(Preserve is not emitted — developer must copy manually)* |

---

### Constants (`Const`)

| VB6 | Python 3 |
|-----|----------|
| `Const PI = 3.14159` | `PI = 3.14159  # const` |
| `Const MAX As Integer = 100` | `MAX = 100  # const` |

Python has no `const` keyword; the `# const` comment is a marker only.

---

## Control Flow

### If / ElseIf / Else

| VB6 | Python 3 |
|-----|----------|
| `If x > 0 Then` | `if x > 0:` |
| `ElseIf x = 0 Then` | `elif x == 0:` |
| `Else` | `else:` |
| `End If` | *(decrements indent)* |

**Edge case:** bare `=` inside conditions is converted to `==`. This uses negative-lookbehind regex and may occasionally misfire in complex compound conditions — review generated output.

---

### For / Next Loop

| VB6 | Python 3 |
|-----|----------|
| `For i = 1 To 10` | `for i in range(1, 11):` |
| `For i = 0 To n - 1` | `for i in range(0, n):` |
| `For i = 10 To 1 Step -1` | `for i in range(10, 0, -1):` |
| `Next i` / `Next` | *(decrements indent)* |

**Edge case:** non-literal step values produce a `# TODO: verify step direction` comment since range boundary adjustment requires knowing the sign at runtime.

---

### Do While / Loop

| VB6 | Python 3 |
|-----|----------|
| `Do While x < 10` | `while x < 10:` |
| `Loop` | *(decrements indent)* |
| `Do` | `while True:  # VB6 Do / Loop While` |
| `Loop While condition` | `if not (condition): break` |

---

### Select Case → match/case (Python 3.10+)

| VB6 | Python 3 |
|-----|----------|
| `Select Case x` | `match x:` |
| `Case 1` | `case 1:` |
| `Case 1, 2, 3` | `case 1 \| 2 \| 3:` |
| `Case Else` | `case _:` |
| `End Select` | *(decrements indent)* |

**Limitation:** `Select Case` nesting is tracked with flat boolean variables, not a stack. Nested `Select Case` inside another `Select Case` will produce incorrect indentation.

---

## Functions & Subs

### Sub

| VB6 | Python 3 |
|-----|----------|
| `Sub MySub()` | `def my_sub():` |
| `Public Sub Calculate(ByVal x As Integer)` | `def calculate(x: int):` |
| `End Sub` | *(decrements indent)* |
| `Exit Sub` | `return` |

- Names are converted from PascalCase to camelCase (first character lowercased)
- `ByRef` parameters emit a `# NOTE: param is ByRef` comment — Python has no native ByRef; use a list or object for mutation
- `Sub Main` triggers `if __name__ == "__main__": main()` at end of file

---

### Function

| VB6 | Python 3 |
|-----|----------|
| `Function Add(a As Integer, b As Integer) As Integer` | `def add(a: int, b: int) -> int:` |
| `FunctionName = value` *(inside function body)* | `return value` |
| `Exit Function` | `return` |
| `End Function` | *(decrements indent)* |

---

## Strings

| VB6 | Python 3 |
|-----|----------|
| `s & t` | `s + t` *(lossy — no `str()` cast)* |
| `Len(s)` | `len(s)` |
| `Mid(s, 2, 3)` | `s[1:4]` *(1-indexed → 0-indexed)* |
| `Mid(s, 2)` | `s[1:]` |
| `Left(s, 3)` | `s[:3]` |
| `Right(s, 3)` | `s[-3:]` |
| `UCase(s)` | `s.upper()` |
| `LCase(s)` | `s.lower()` |
| `Trim(s)` | `s.strip()` |
| `LTrim(s)` | `s.lstrip()` |
| `RTrim(s)` | `s.rstrip()` |
| `Chr(65)` | `chr(65)` |
| `CStr(x)` | `str(x)` |

**Known limitation:** `s & t` converts to `s + t` without `str()` wrapping. If `s` or `t` is a number, the generated code will raise `TypeError` at runtime. Add `str()` casts where needed.

All string function substitutions use a balanced-parenthesis scanner (not naive regex), so nested calls like `UCase(Trim(s))` are handled correctly.

---

## File I/O

| VB6 | Python 3 |
|-----|----------|
| `Open "file.txt" For Output As #1` | `_file_1 = open("file.txt", "w")  # TODO: use 'with' block` |
| `Open "file.txt" For Input As #1` | `_file_1 = open("file.txt", "r")  # TODO: use 'with' block` |
| `Open "file.txt" For Append As #1` | `_file_1 = open("file.txt", "a")  # TODO: use 'with' block` |
| `Print #1, data` | `_file_1.write(str(data) + "\n")` |
| `Line Input #1, s` | `s = _file_1.readline().rstrip("\n")` |
| `Close #1` | `_file_1.close()` |
| `EOF(1)` | `_is_eof(1)` *(stub — must be implemented)* |
| `FreeFile` | `_free_file()` *(stub — must be implemented)* |

**Note:** `_is_eof()` and `_free_file()` are undefined stubs in the generated output. Replace them with proper Python file position checks.

---

## Error Handling

| VB6 | Python 3 |
|-----|----------|
| `On Error GoTo ErrHandler` | `# VB6 'On Error GoTo ErrHandler'` + `try:` block |
| `ErrHandler:` *(label)* | `except Exception as e:  # VB6 label: ErrHandler` |
| `On Error Resume Next` | `# TODO: VB6 'On Error Resume Next'` |
| `Resume Next` | `pass  # VB6 Resume Next` |
| `On Error GoTo 0` | `# VB6 'On Error GoTo 0' — normal error handling re-enabled` |
| `Err.Number` | `type(e).__name__` |
| `Err.Description` | `str(e)` |

**How it works:** `On Error GoTo Label` emits a `try:` block that increases indentation. When the label line is encountered, the converter emits `except Exception as e:`. The `scope_stack` mechanism ensures `End Sub`/`End Function` restores indentation correctly even with nested `try` blocks.

---

## User-Defined Types

| VB6 | Python 3 |
|-----|----------|
| `Type Point` | `@dataclass` + `class Point:` |
| `x As Integer` *(field)* | `x: int = 0` |
| `name As String` *(field)* | `name: str = ""` |
| `data(10) As Integer` *(array field)* | `data: list = field(default_factory=list)` |
| `End Type` | *(decrements indent)* |

Requires `from dataclasses import dataclass, field` — added automatically to the import block when a `Type` block is detected.

---

## Math Operations

| VB6 | Python 3 |
|-----|----------|
| `Sqr(x)` | `math.sqrt(x)` |
| `Abs(x)` | `abs(x)` |
| `Int(x)` | `int(x)` |
| `x ^ y` | `x ** y` |
| `x Mod y` | `x % y` |
| `x \ y` *(integer division)* | `x // y` |
| `CInt(x)` | `int(x)` |
| `CDbl(x)` / `CSng(x)` | `float(x)` |
| `CBool(x)` | `bool(x)` |

`import math` is added automatically to the import block when `math.sqrt` appears in the generated output.

---

## I/O and Dialogs

| VB6 | Python 3 |
|-----|----------|
| `MsgBox "Hello"` *(statement)* | `print("Hello")  # VB6 MsgBox` |
| `MsgBox("Hello", vbYesNo)` *(expression)* | `input("Hello")  # TODO: was MsgBox — handle response` |
| `InputBox("Enter:")` | `input("Enter:")` |

VB6 dialog constants (`vbYesNo`, `vbOK`, etc.) are replaced with their numeric equivalents.

---

## Comments

| VB6 | Python 3 |
|-----|----------|
| `' This is a comment` | `# This is a comment` |
| `Rem This is a comment` | `# This is a comment` |
| `x = 1  ' inline comment` | *(inline comment stripped; only the statement is emitted)* |

---

## VB6 Type Mapping

| VB6 Type | Python Type | Default Value |
|----------|-------------|---------------|
| `Integer` | `int` | `0` |
| `Long` | `int` | `0` |
| `Byte` | `int` | `0` |
| `Single` | `float` | `0.0` |
| `Double` | `float` | `0.0` |
| `Currency` | `float` | `0.0` |
| `String` | `str` | `""` |
| `Boolean` | `bool` | `False` |
| `Variant` | `Any` | `None` |
| `Object` | `object` | `None` |
| `Date` | `str` | `""` |
| *(user-defined)* | `Any` | `None` |
