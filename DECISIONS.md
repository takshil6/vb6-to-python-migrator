# VB6-to-Python — Design Decisions

Key architectural choices and why they were made.

---

## Parser Design

### Line-by-line, not a full grammar
**Decision:** The parser processes VB6 one line at a time using regex, not a formal grammar/AST.  
**Why:** VB6 is a line-oriented language — each statement is on its own line. A full ANTLR/PLY grammar would be over-engineered for a migration helper. Regex per-construct is readable, debuggable, and fast enough.

### `unknown` node instead of raising
**Decision:** Any line that doesn't match a known pattern becomes `{"type": "unknown", "text": clean_line}`.  
**Why:** The converter emits `# [VB6] original line` for unknowns. Nothing is silently dropped — the developer can see exactly what wasn't translated.

### Context dict (mutable, passed by reference)
**Decision:** `parse_line(line, context)` mutates a shared `context` dict instead of returning state.  
**Why:** Keeps the function signature simple. The context tracks `in_sub`, `in_function`, `in_type`, `current_scope` — essential for detecting function return assignments (`FuncName = value`) and type fields.

### Function return detection
**Decision:** Inside a Function block, `FuncName = value` is detected as `func_return`, not `assignment`.  
**Why:** VB6 functions return by assigning to their own name. Without this, every return would be treated as a variable assignment and translated wrong.

---

## Converter Design

### `_balanced_sub` with string-aware scanning
**Decision:** String function conversions (`UCase`, `Left`, `Trim`, etc.) use a character-by-character scanner that tracks string literal boundaries, not just regex search.  
**Why:** Naive `re.sub` would match `Left` inside `"Left(5) : "` string literals. This breaks output like `"Left(5) : " & Left(Trim(s), 5)`. The balanced scanner skips matches inside `"..."`.

### `scope_stack` for Sub/Function depth
**Decision:** A stack saves `depth` before each `sub_start`/`function_start` and restores it on `end_sub`/`function_end`, instead of just doing `depth -= 1`.  
**Why:** `On Error GoTo label` emits a `try:` block, which increments depth. Without the stack, `End Sub` would only undo one level and leave the next function nested inside the previous one's except block.

### `match/case` for `Select Case` (Python 3.10+)
**Decision:** VB6 `Select Case` → Python `match/case`, not a chain of `if/elif`.  
**Why:** `match/case` is semantically equivalent and more readable. The project targets Python 3.10+. `Case 6, 7` → `case 6 | 7:` is clean.

### `@dataclass` for `Type`/`End Type`
**Decision:** VB6 user-defined types → Python `@dataclass`.  
**Why:** Dataclasses are the idiomatic Python equivalent of C-style structs. They give `__init__`, `__repr__`, and field defaults automatically.

### `&` concatenation → `+` (lossy)
**Decision:** VB6 `x & y` string concatenation becomes `x + y` in Python.  
**Why:** Python's `+` doesn't auto-coerce types like VB6's `&`. The generated code may have `"text" + int_var` which will fail at runtime. This is documented as a known limitation — the alternative (wrapping every operand in `str()`) produces ugly code. The developer should fix these manually, usually by using f-strings.

### File handle variable names
**Decision:** When `Open "file" For Output As #fileNum` uses a variable name (not a literal number like `#1`), we use `fileNum` directly as the Python file object variable.  
**Why:** `fileNum = open(path, 'w')` is clean Python. Using `_file_fileNum = open(...)` and then `_file_fileNum.write(...)` throughout is ugly and harder to follow.

### Never call `sys.exit()` in converter
**Decision:** `convert_file()` always returns a string. It doesn't write unless `output_path` is given.  
**Why:** Makes it testable and composable. CLI and GUI call it and decide what to do with the output.

---

## VB6 → Python Type Mapping

| VB6 Type | Python Type | Default Value |
|---|---|---|
| Integer | int | 0 |
| Long | int | 0 |
| Byte | int | 0 |
| Single | float | 0.0 |
| Double | float | 0.0 |
| Currency | float | 0.0 |
| String | str | "" |
| Boolean | bool | False |
| Variant | Any | None |
| Object | object | None |
| Date | str | "" |
| (user-defined type) | Any | None |

---

## VB6 Construct → Python Mapping

| VB6 | Python |
|---|---|
| `Sub Main()` | `def main():` + `if __name__ == "__main__": main()` |
| `Sub Name(params)` | `def name(params):` |
| `Function Name() As Type` | `def name() -> py_type:` |
| `FuncName = value` (return) | `return value` |
| `Dim x As Integer` | `x: int = 0` |
| `Dim arr(10) As Integer` | `arr = [0] * 11` (VB6 is 0-inclusive) |
| `Dim arr() As Integer` | `arr: list = []` |
| `ReDim arr(N)` | `arr = [0] * (N + 1)` |
| `Const PI = 3.14` | `PI = 3.14  # const` |
| `If cond Then` | `if cond:` |
| `ElseIf cond Then` | `elif cond:` |
| `For i = 1 To 10` | `for i in range(1, 11):` |
| `For i = 10 To 0 Step -2` | `for i in range(10, -1, -2):` |
| `Do While cond` | `while cond:` |
| `Do` / `Loop While cond` | `while True:` ... `if not (cond): break` |
| `Select Case x` | `match x:` |
| `Case 1` | `case 1:` |
| `Case 6, 7` | `case 6 \| 7:` |
| `Case Else` | `case _:` |
| `MsgBox "text"` | `print("text")  # VB6 MsgBox` |
| `InputBox("prompt")` | `input("prompt")` |
| `x & y` | `x + y` (⚠ may need `str()` casts) |
| `Len(x)` | `len(x)` |
| `Mid(s, start, len)` | `s[start-1:start-1+len]` |
| `Left(s, n)` | `s[:n]` |
| `Right(s, n)` | `s[-n:]` |
| `UCase(x)` | `x.upper()` |
| `Trim(x)` | `x.strip()` |
| `Sqr(x)` | `math.sqrt(x)` |
| `Int(x)` | `int(x)` |
| `Abs(x)` | `abs(x)` |
| `Mod` | `%` |
| `^` | `**` |
| `\` (integer div) | `//` |
| `<>` | `!=` |
| `Open "f" For Output As #1` | `_file_1 = open("f", 'w')` |
| `Print #1, data` | `_file_1.write(str(data) + "\n")` |
| `Close #1` | `_file_1.close()` |
| `On Error GoTo label` | `try:` ... `except Exception as e:` |
| `On Error Resume Next` | `# TODO: add try/except` |
| `Resume Next` | `pass  # VB6 Resume Next` |
| `Type Name` / `End Type` | `@dataclass\nclass Name:` |
| `Exit Sub` / `Exit Function` | `return` |
| `' comment` | `# comment` |
| unknown line | `# [VB6] original line` |
