# VB6-to-Python — Session State & Handoff

> Last updated: 2026-04-02  
> Use this file to resume in a new chat. Read it top-to-bottom before asking for the next task.

---

## What This Project Is

A Python 3 desktop tool that migrates Visual Basic 6 `.bas` files to Python 3.
Portfolio project for NuWorks — targets a clean, well-documented codebase.

Full description: see `README.md`.

---

## What Has Been Built (Committed)

### Commit 1 — `19b306f` — Scaffold
| File | Status | Notes |
|---|---|---|
| `main.py` | Done | argparse router: `--gui` and `--cli` are mutually exclusive |
| `requirements.txt` | Done | Only `pytest` — everything else is stdlib |
| `.gitignore` | Done | Ignores `results.db`, `output/`, `__pycache__`, `.venv` |
| `README.md` | Done | Features, tech stack, usage, construct table, project tree |
| `src/__init__.py` | Done | Empty |
| `src/db.py` | Done | Full SQLite layer — see details below |
| `src/gui.py` | Placeholder | Stub only — `launch_gui()` raises `NotImplementedError` |
| `src/cli.py` | Placeholder | Stub only — `run_cli()` raises `NotImplementedError` |
| `samples/*.bas` | Done | 15 valid VB6 files, one construct each |

### Commit 2 — `531d129` — Core Engine
| File | Status | Notes |
|---|---|---|
| `src/parser.py` | Done | Full line-by-line VB6 parser |
| `src/converter.py` | Done | Full Python 3 code generator |

---

## Current File Details

### `src/db.py`
- Tables: `migrations` (id, source_file, status, timestamp, error_msg) and `test_results` (id, test_name, construct_type, passed, expected_hash, actual_hash, timestamp)
- Functions: `init_db()`, `log_migration()`, `log_test_result()`, `get_migration_summary()`, `get_test_summary()`
- DB file: `results.db` in project root (auto-created by `init_db()`)
- **NOT yet wired up** — CLI and GUI stubs don't call it yet

### `src/parser.py`
- Entry: `parse_file(filepath) -> list[dict]`, `parse_line(line, context) -> dict`
- 21 node types: `sub_start`, `sub_end`, `function_start`, `function_end`, `func_return`, `dim`, `redim`, `const`, `if`, `elseif`, `else`, `end_if`, `for_start`, `for_end`, `do_while_start`, `do_start`, `loop_while`, `do_while_end`, `select_case`, `case`, `case_else`, `end_select`, `msgbox`, `open_file`, `close_file`, `print_file`, `line_input`, `on_error`, `resume_next`, `label`, `exit_sub`, `exit_function`, `type_start`, `type_end`, `type_field`, `call`, `assignment`, `comment`, `blank`, `unknown`
- Context dict tracks: `in_sub`, `in_function`, `in_type`, `current_scope`, `current_type`
- Unknown lines → `{"type": "unknown", ...}` — nothing dropped silently
- Tested: all 15 sample files parse without exceptions

### `src/converter.py`
- Entry: `convert_file(source_path, output_path=None) -> str`
- Key internals:
  - `_balanced_sub(func_name, transform, text)` — replaces `Func(args)` while skipping matches inside string literals and handling nested parens. **This is the critical correctness fix** — naive regex breaks on `"Left(5) : " & Left(Trim(s), 5)`.
  - `convert_expression(expr, is_condition=False)` — handles operators, VB6 builtins, string concat `&` → `+`
  - `scope_stack` — saves `depth` before each Sub/Function, restores on End Sub/End Function. **Required** because `On Error GoTo` opens a `try:` block that otherwise leaks depth.
  - `_for_range()` — builds Python `range()` with inclusive-end adjustment and step direction
- Conversion rules: see `DECISIONS.md` for full mapping table
- Auto-detects needed imports: `import math` (when `Sqr` used), `from dataclasses import dataclass, field` (when `Type` used)
- `Sub Main()` → adds `if __name__ == "__main__": main()` footer
- Tested: all 15 sample files convert without exceptions

---

## What Is NOT Built Yet (Next Steps in Order)

### Step 3 — `src/cli.py` (next up)
Implement `run_cli(input_path, output_dir, log=True)`:
- Glob `*.bas` under `input_path` (file or directory)
- For each: call `convert_file(src, output_path)` 
- Call `init_db()` then `log_migration(source_file, status, error_msg)` for each result
- Print progress: `✓ hello.bas -> output/hello.py`
- Print summary: `N converted, M failed`
- Exit code 0 if all succeed, 1 if any failed

### Step 4 — `tests/` directory
Build pytest regression suite:
- `tests/__init__.py`
- `tests/test_parser.py` — one test per node type, parametrized over samples
- `tests/test_converter.py` — snapshot/hash tests: convert each sample, compare output hash to expected. Use `log_test_result()` from `src/db.py`.
- `tests/conftest.py` — shared fixtures (temp output dir, db init)
- Run: `pytest tests/ -v`

### Step 5 — `src/gui.py`
Implement `launch_gui()` with Tkinter:
- Left pane: file browser (Listbox or ttk.Treeview showing `.bas` files)
- Center: side-by-side Text widgets (VB6 source | generated Python)
- Toolbar: Open File, Open Folder, Convert, Clear
- Status bar: migration result + DB row count
- Calls `init_db()` on startup, `log_migration()` on each convert

### Step 6 — Polish
- Wire `--no-log` flag in CLI (already in argparse, just skip `log_migration` calls)
- Handle `output/` directory creation in CLI
- Add `CHANGELOG.md`

---

## Known Limitations in Current Code

| Issue | Location | Severity | Fix |
|---|---|---|---|
| `&` concat → `+` without `str()` cast | `converter.py:convert_expression` | Medium | `"text" + int_var` will fail at runtime. Needs `str()` wrapping of non-literal operands. |
| `_is_eof()` is undefined stub | `converter.py` | Low | Generated file has `_is_eof(handle)` — developer must replace with `while True: line = f.readline(); if not line: break` |
| `_free_file()` is undefined stub | `converter.py` | Low | VB6 `FreeFile` has no Python equivalent. Just assign the file object directly. |
| `Dim p As Person` → `p: Any = None` | `parser.py:VB6_TYPE_MAP` | Low | User-defined types not in the map default to `Any`. Correct — developer needs to update type annotation. |
| `ByRef` scalar params | `converter.py:_fmt_params` | Low | Flagged with `# ByRef` comment. Python can't truly mirror ByRef for `int`/`str`. Use list wrapper. |
| Integer division spacing | `converter.py:convert_expression` | Cosmetic | `a \ b` → `a  //  b` (extra spaces). Harmless, easy `re.sub` cleanup. |
| `Select Case` nesting | `converter.py` | Low | Only one level of `match/case` tracked. Nested Select Case would break depth. Rare in real code. |

---

## Project Structure (Current)

```
VB6-to-Python/
├── main.py               ✓ Done
├── requirements.txt      ✓ Done
├── README.md             ✓ Done
├── SESSION_STATE.md      ✓ This file
├── DECISIONS.md          ✓ Design rationale
├── .gitignore            ✓ Done
├── src/
│   ├── __init__.py       ✓ Done
│   ├── db.py             ✓ Done (not wired to CLI/GUI yet)
│   ├── parser.py         ✓ Done
│   ├── converter.py      ✓ Done
│   ├── cli.py            ⬜ Placeholder — implement next
│   └── gui.py            ⬜ Placeholder — implement after tests
├── samples/              ✓ 15 .bas files
├── tests/                ⬜ Not created yet
└── output/               ⬜ Gitignored, created at runtime
```

---

## Quick Sanity Check Commands

```bash
# Verify entry point
python main.py --help

# Convert a single file
python -c "from src.converter import convert_file; print(convert_file('samples/hello.bas'))"

# Batch convert all samples (no crashes = good)
python -c "
import os; from src.converter import convert_file
for f in sorted(f for f in os.listdir('samples') if f.endswith('.bas')):
    convert_file(f'samples/{f}')
    print(f'OK: {f}')
"
```

---

## Git Log

```
531d129  feat: add VB6 parser and Python 3 converter engine
19b306f  feat: scaffold VB6-to-Python project structure
```
