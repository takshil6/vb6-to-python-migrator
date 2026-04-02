"""
src/cli.py — CLI Batch Processing

Entry point: run_cli(args) where args is the argparse Namespace from main.py.

Globs .bas files from --input (file or directory), runs the parser + converter
on each, writes .py files to --output, and logs results to SQLite via src/db.py.
"""

import argparse
import sys
from pathlib import Path

from src.converter import convert_file
from src.db import init_db, log_migration


def _collect_bas_files(input_path: Path) -> list[Path]:
    if input_path.is_file():
        if input_path.suffix.lower() != '.bas':
            print(f"Warning: {input_path.name} is not a .bas file.", file=sys.stderr)
        return [input_path]
    if input_path.is_dir():
        return sorted(input_path.glob('*.bas'))
    print(f"Error: '{input_path}' is not a valid file or directory.", file=sys.stderr)
    sys.exit(1)


def _print_summary(total: int, succeeded: int, failed: int, output_dir: Path, dry_run: bool) -> None:
    print()
    print("Migration Summary")
    print("-----------------")
    print(f"Total files:  {total}")
    print(f"Succeeded:    {succeeded}")
    print(f"Failed:       {failed}")
    if dry_run:
        print("Mode:         dry-run (no files written)")
    else:
        print(f"Output dir:   {output_dir}/")


def run_cli(args: argparse.Namespace) -> None:
    """Main CLI entry point. args is the argparse Namespace from main.py."""
    input_path = Path(args.input)
    output_dir = Path(args.output)
    dry_run    = getattr(args, 'dry_run', False)
    verbose    = getattr(args, 'verbose', False)
    do_log     = not getattr(args, 'no_log', False)

    bas_files = _collect_bas_files(input_path)
    if not bas_files:
        print(f"No .bas files found in '{input_path}'.")
        return

    if not dry_run:
        output_dir.mkdir(parents=True, exist_ok=True)
        if do_log:
            init_db()

    succeeded, failed = 0, 0
    failures: list[tuple[str, str]] = []

    for bas_path in bas_files:
        out_path = output_dir / (bas_path.stem + '.py') if not dry_run else None

        try:
            py_source = convert_file(str(bas_path), str(out_path) if out_path else None)
            succeeded += 1

            if verbose:
                if dry_run:
                    print(f"  [dry-run] {bas_path.name}")
                else:
                    print(f"  OK  {bas_path.name} -> {out_path}")

            if dry_run:
                # Show a short preview (first 10 lines of output)
                preview = '\n'.join(py_source.splitlines()[:10])
                print(f"\n-- {bas_path.name} preview --")
                print(preview)
                if py_source.count('\n') > 10:
                    print("  ... (truncated)")

            if do_log and not dry_run:
                log_migration(str(bas_path), 'success')

        except Exception as exc:
            failed += 1
            failures.append((bas_path.name, str(exc)))
            print(f"  FAIL {bas_path.name}: {exc}", file=sys.stderr)
            if do_log and not dry_run:
                log_migration(str(bas_path), 'failed', str(exc))

    _print_summary(len(bas_files), succeeded, failed, output_dir, dry_run)

    if failures:
        print("\nFailed files:")
        for name, err in failures:
            print(f"  {name}: {err}")
