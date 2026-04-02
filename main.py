"""
VB6-to-Python Migration Tool — Entry Point

Routes execution to GUI mode (Tkinter) or CLI batch mode based on argparse flags.
No args → launches GUI by default. Business logic lives in src/.
"""

import argparse
import sys


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="vb6migrate",
        description="Migrate Visual Basic 6 source files to Python 3.",
    )

    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--gui",
        action="store_true",
        help="Launch the Tkinter GUI application (default when no args given).",
    )
    mode.add_argument(
        "--cli",
        action="store_true",
        help="Run in headless CLI batch mode.",
    )

    # CLI-mode options
    parser.add_argument(
        "--input",
        metavar="DIR_OR_FILE",
        help="Input .bas file or directory (required for --cli).",
    )
    parser.add_argument(
        "--output",
        metavar="DIR",
        default="output/",
        help="Output directory for generated .py files (default: output/).",
    )
    parser.add_argument(
        "--no-log",
        action="store_true",
        help="Skip writing results to results.db.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Parse and preview conversion without writing files.",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Print each file's migration status to stdout.",
    )
    parser.add_argument(
        "--summary",
        action="store_true",
        help="Print a summary table after batch conversion (always shown in --cli mode).",
    )

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    # No mode flag → default to GUI
    if not args.cli and not args.gui:
        args.gui = True

    if args.gui:
        from src.gui import run_gui
        run_gui()

    elif args.cli:
        if not args.input:
            parser.error("--cli requires --input <dir or file>")
        from src.cli import run_cli
        run_cli(args)


if __name__ == "__main__":
    main()
