# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

Python 3 tool that migrates Visual Basic 6 `.bas` source files to Python 3. Portfolio project — clean, well-documented code matters. Targets Python 3.10+ (uses `match/case`). No external dependencies except `pytest`; everything else is stdlib.

## Commands

```bash
# Verify entry point
python main.py --help

# Convert a single file (quick smoke test)
python -c "from src.converter import convert_file; print(convert_file('samples/hello.bas'))"

# Batch convert all 15 samples (0 exceptions = good)
python -c "
import os; from src.converter import convert_file
for f in sorted(f for f in os.listdir('samples') if f.endswith('.bas')):
    convert_file(f'samples/{f}'); print(f'OK: {f}')
"

# CLI mode (once src/cli.py is implemented)
python main.py --cli --input samples/ --output output/

# Run tests (once tests/ directory exists)
pytest tests/ -v
pytest tests/test_converter.py::test_hello -v   # single test
```

## Architecture

The pipeline is strictly one-way: `.bas` file → `parse_file()` → list of node dicts → `convert_file()` → Python source string.

### `src/parser.py`
Line-by-line VB6 lexer. `parse_file(filepath)` iterates lines and calls `parse_line(line, context)` for each. Each node is a plain dict: `{"type": "...", "raw": "original line", ...type-specific keys}`. The `context` dict is mutated in place to track scope (`in_sub`, `in_function`, `in_type`, `current_scope`). Unknown lines become `{"type": "unknown"}` — nothing is dropped. Pattern matching is done with ~30 compiled regexes, all `re.IGNORECASE`.

Critical ordering in `parse_line`: block-enders (`End Sub`, `End If`, etc.) are checked before block-starters; `Type` fields are only matched when `context["in_type"]` is True; function-return assignments (`FuncName = value`) are detected by checking the LHS against `context["current_scope"]` before falling through to the generic `assignment` pattern.

### `src/converter.py`
AST walker. `convert_file(source_path, output_path=None)` calls `parse_file()` then iterates nodes, building a `body` list of strings with 4-space indentation controlled by a `depth` integer.

Two non-obvious mechanisms:
1. **`scope_stack`** — saves `depth` before each `sub_start`/`function_start`, restores it on `sub_end`/`function_end`. Required because `On Error GoTo` emits a `try:` block that increments depth; without the stack, `End Sub` only decrements by 1 and the next function ends up nested inside the previous one's `except` block.
2. **`_balanced_sub(func_name, transform, text)`** — replaces `Func(args)` using a char-by-char scanner that tracks string literal boundaries, not regex search. Necessary because `"Left(5) : "` contains the word `Left(` and naive regex would corrupt the string literal.

`convert_expression(expr, is_condition=False)` handles operator translation (`&`→`+`, `Mod`→`%`, `^`→`**`, `\`→`//`, `<>`→`!=`) and VB6 builtins. Pass `is_condition=True` for `if`/`while`/`for` conditions to enable bare `=` → `==` substitution.

### `src/db.py`
SQLite persistence. `init_db()` must be called once before any logging. `DB_PATH` resolves to `results.db` in the project root. Two tables: `migrations` (per-file status) and `test_results` (regression hashes). Currently not wired to CLI or GUI — those stubs raise `NotImplementedError`.

### `src/cli.py` and `src/gui.py`
Both are stubs. `src/cli.py` needs to implement `run_cli(input_path, output_dir, log=True)`: glob `*.bas`, call `convert_file()` per file, call `init_db()` + `log_migration()` when `log=True`. `src/gui.py` needs to implement `launch_gui()` with Tkinter.

## Known Limitations to Keep in Mind

- `&` concatenation converts to `+` without `str()` wrapping — generated code may fail at runtime when mixing strings and integers. This is by design (lossy but readable); add a comment when you see it.
- `_is_eof()` and `_free_file()` appear in generated file I/O code — they are undefined stubs the developer must replace.
- `Dim p As Person` (user-defined type) maps to `p: Any = None` because user types aren't in `VB6_TYPE_MAP`.
- `Select Case` nesting is tracked with flat variables (`in_select`, `in_case_body`), not a stack — nested `Select Case` would break depth.

## Session State

`SESSION_STATE.md` — what's done, what's next (CLI → tests → GUI), and current limitations.  
`DECISIONS.md` — rationale for every non-obvious design choice, plus the full VB6→Python mapping table.
