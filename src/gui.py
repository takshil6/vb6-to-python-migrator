"""
src/gui.py — Tkinter Desktop GUI

Layout:
  Top    — file/directory selection, output dir picker
  Middle — file listbox (left) | VB6 source pane | Python 3 output pane
  Bottom — Convert + Run Tests buttons
  Footer — status bar

Entry points:
  run_gui()    — called from main.py
  launch_gui() — alias kept for backward compatibility
"""

import subprocess
import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, scrolledtext, ttk

from src.converter import convert_file
from src.db import init_db, log_migration


# ── Constants ────────────────────────────────────────────────────────────────

CODE_FONT   = ("Consolas", 10) if sys.platform == "win32" else ("Courier", 10)
WINDOW_SIZE = "900x650"
WINDOW_TITLE = "VB6 → Python 3 Migration Tool"


# ── Main App class ───────────────────────────────────────────────────────────

class MigrationApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title(WINDOW_TITLE)
        self.root.geometry(WINDOW_SIZE)
        self.root.minsize(700, 500)

        self.selected_files: list[Path] = []
        self.output_dir = tk.StringVar(value="output/")
        self.status_msg = tk.StringVar(value="Ready")

        self._build_ui()

    # ── UI construction ───────────────────────────────────────────────────────

    def _build_ui(self) -> None:
        self._build_top_frame()
        self._build_middle_frame()
        self._build_bottom_frame()
        self._build_status_bar()

    def _build_top_frame(self) -> None:
        top = ttk.LabelFrame(self.root, text="File Selection", padding=6)
        top.pack(fill=tk.X, padx=8, pady=(6, 2))

        # Row 0 — input selection
        ttk.Button(top, text="Select VB6 File(s)", command=self._select_files).grid(
            row=0, column=0, padx=(0, 6), pady=2, sticky=tk.W
        )
        ttk.Button(top, text="Select Directory", command=self._select_directory).grid(
            row=0, column=1, padx=(0, 12), pady=2, sticky=tk.W
        )
        self._selection_label = ttk.Label(top, text="No files selected", foreground="#666")
        self._selection_label.grid(row=0, column=2, sticky=tk.W, padx=4)

        # Row 1 — output dir
        ttk.Label(top, text="Output Dir:").grid(row=1, column=0, sticky=tk.E, padx=(0, 4), pady=2)
        ttk.Entry(top, textvariable=self.output_dir, width=36).grid(
            row=1, column=1, columnspan=2, sticky=tk.W, pady=2
        )
        ttk.Button(top, text="Browse…", command=self._browse_output).grid(
            row=1, column=3, padx=4, pady=2
        )

    def _build_middle_frame(self) -> None:
        mid = ttk.Frame(self.root)
        mid.pack(fill=tk.BOTH, expand=True, padx=8, pady=2)
        mid.columnconfigure(1, weight=1)
        mid.columnconfigure(2, weight=1)
        mid.rowconfigure(0, weight=1)

        # Left — file listbox
        list_frame = ttk.LabelFrame(mid, text="Files", padding=4)
        list_frame.grid(row=0, column=0, sticky=tk.NSEW, padx=(0, 4))
        list_frame.rowconfigure(0, weight=1)

        self._file_listbox = tk.Listbox(list_frame, width=22, selectmode=tk.SINGLE,
                                         font=("Segoe UI", 9))
        self._file_listbox.grid(row=0, column=0, sticky=tk.NSEW)
        list_frame.columnconfigure(0, weight=1)

        list_sb = ttk.Scrollbar(list_frame, orient=tk.VERTICAL,
                                 command=self._file_listbox.yview)
        list_sb.grid(row=0, column=1, sticky=tk.NS)
        self._file_listbox.config(yscrollcommand=list_sb.set)
        self._file_listbox.bind("<<ListboxSelect>>", self._on_file_select)

        # Centre — VB6 source
        vb6_frame = ttk.LabelFrame(mid, text="VB6 Source", padding=4)
        vb6_frame.grid(row=0, column=1, sticky=tk.NSEW, padx=2)
        vb6_frame.rowconfigure(0, weight=1)
        vb6_frame.columnconfigure(0, weight=1)

        self._vb6_text = scrolledtext.ScrolledText(
            vb6_frame, font=CODE_FONT, wrap=tk.NONE, state=tk.DISABLED,
            background="#1e1e1e", foreground="#d4d4d4", insertbackground="white"
        )
        self._vb6_text.grid(row=0, column=0, sticky=tk.NSEW)

        # Right — Python output
        py_frame = ttk.LabelFrame(mid, text="Python 3 Output", padding=4)
        py_frame.grid(row=0, column=2, sticky=tk.NSEW, padx=(2, 0))
        py_frame.rowconfigure(0, weight=1)
        py_frame.columnconfigure(0, weight=1)

        self._py_text = scrolledtext.ScrolledText(
            py_frame, font=CODE_FONT, wrap=tk.NONE, state=tk.DISABLED,
            background="#1e1e2e", foreground="#cdd6f4", insertbackground="white"
        )
        self._py_text.grid(row=0, column=0, sticky=tk.NSEW)

    def _build_bottom_frame(self) -> None:
        bot = ttk.Frame(self.root, padding=(8, 4))
        bot.pack(fill=tk.X, padx=0, pady=2)

        ttk.Button(bot, text="Convert", command=self._run_conversion, width=14).pack(
            side=tk.LEFT, padx=(0, 6)
        )
        ttk.Button(bot, text="Run Tests", command=self._run_tests, width=14).pack(
            side=tk.LEFT, padx=(0, 6)
        )
        ttk.Button(bot, text="Clear", command=self._clear_panes, width=10).pack(
            side=tk.LEFT
        )

    def _build_status_bar(self) -> None:
        bar = ttk.Label(self.root, textvariable=self.status_msg,
                        relief=tk.SUNKEN, anchor=tk.W, padding=(6, 2))
        bar.pack(fill=tk.X, side=tk.BOTTOM, padx=0, pady=0)

    # ── File selection callbacks ───────────────────────────────────────────────

    def _select_files(self) -> None:
        paths = filedialog.askopenfilenames(
            title="Select VB6 .bas files",
            filetypes=[("VB6 Source Files", "*.bas"), ("All Files", "*.*")],
        )
        if not paths:
            return
        self.selected_files = [Path(p) for p in paths]
        self._refresh_file_list()

    def _select_directory(self) -> None:
        d = filedialog.askdirectory(title="Select directory containing .bas files")
        if not d:
            return
        self.selected_files = sorted(Path(d).glob("*.bas"))
        if not self.selected_files:
            messagebox.showinfo("No Files Found", f"No .bas files found in:\n{d}")
            return
        self._refresh_file_list()

    def _browse_output(self) -> None:
        d = filedialog.askdirectory(title="Select output directory")
        if d:
            self.output_dir.set(d)

    def _refresh_file_list(self) -> None:
        self._file_listbox.delete(0, tk.END)
        for f in self.selected_files:
            self._file_listbox.insert(tk.END, f.name)

        count = len(self.selected_files)
        label = self.selected_files[0].name if count == 1 else f"{count} files selected"
        self._selection_label.config(text=label, foreground="black")

        # Auto-select and preview first file
        if self.selected_files:
            self._file_listbox.selection_set(0)
            self._preview_file(self.selected_files[0])

        self.status_msg.set(f"Loaded {count} file(s) — click Convert to migrate")

    def _on_file_select(self, _event=None) -> None:
        sel = self._file_listbox.curselection()
        if not sel:
            return
        idx = sel[0]
        if 0 <= idx < len(self.selected_files):
            self._preview_file(self.selected_files[idx])

    # ── Preview ───────────────────────────────────────────────────────────────

    def _preview_file(self, bas_path: Path) -> None:
        """Load VB6 source into left pane and converted Python into right pane."""
        try:
            vb6_src = bas_path.read_text(encoding="utf-8", errors="replace")
        except Exception as exc:
            self._set_text(self._vb6_text, f"Could not read file:\n{exc}")
            self._set_text(self._py_text, "")
            return

        self._set_text(self._vb6_text, vb6_src)

        try:
            py_src = convert_file(str(bas_path))
            self._set_text(self._py_text, py_src)
        except Exception as exc:
            self._set_text(self._py_text, f"# Conversion error:\n# {exc}")

    def _set_text(self, widget: scrolledtext.ScrolledText, content: str) -> None:
        widget.config(state=tk.NORMAL)
        widget.delete("1.0", tk.END)
        widget.insert("1.0", content)
        widget.config(state=tk.DISABLED)

    # ── Conversion ────────────────────────────────────────────────────────────

    def _run_conversion(self) -> None:
        if not self.selected_files:
            messagebox.showwarning("No Files", "Select one or more .bas files first.")
            return

        output_dir = Path(self.output_dir.get())
        output_dir.mkdir(parents=True, exist_ok=True)
        init_db()

        succeeded, failed = 0, 0

        for bas_path in self.selected_files:
            out_path = output_dir / (bas_path.stem + ".py")
            try:
                convert_file(str(bas_path), str(out_path))
                log_migration(str(bas_path), "success")
                succeeded += 1
            except Exception as exc:
                log_migration(str(bas_path), "failed", str(exc))
                failed += 1

        total = len(self.selected_files)
        msg = f"Converted {total} file(s) — {succeeded} passed, {failed} failed"
        self.status_msg.set(msg)

        if failed == 0:
            messagebox.showinfo("Conversion Complete", f"{succeeded}/{total} files converted.\nOutput: {output_dir}")
        else:
            messagebox.showwarning(
                "Conversion Complete (with errors)",
                f"{succeeded} succeeded, {failed} failed.\nCheck results.db for details.\nOutput: {output_dir}"
            )

        # Refresh the preview for the currently selected file
        sel = self._file_listbox.curselection()
        if sel and 0 <= sel[0] < len(self.selected_files):
            self._preview_file(self.selected_files[sel[0]])

    # ── Tests ─────────────────────────────────────────────────────────────────

    def _run_tests(self) -> None:
        project_root = Path(__file__).parent.parent
        tests_dir = project_root / "tests"

        if not tests_dir.exists():
            messagebox.showinfo("No Tests", "tests/ directory not found.\nCreate tests/ and add pytest tests first.")
            return

        self.status_msg.set("Running tests…")
        self.root.update_idletasks()

        try:
            result = subprocess.run(
                [sys.executable, "-m", "pytest", str(tests_dir), "-v", "--tb=short"],
                capture_output=True, text=True, cwd=str(project_root), timeout=60
            )
            output = result.stdout + result.stderr
            passed = output.count(" PASSED")
            failed_count = output.count(" FAILED")
            status = "passed" if result.returncode == 0 else "FAILED"
            self.status_msg.set(f"Tests: {passed} passed, {failed_count} failed — {status}")
            _show_scrollable_result(self.root, "Test Results", output)
        except subprocess.TimeoutExpired:
            self.status_msg.set("Tests timed out after 60s")
            messagebox.showerror("Timeout", "Test run timed out after 60 seconds.")
        except Exception as exc:
            self.status_msg.set(f"Test runner error: {exc}")
            messagebox.showerror("Error", f"Could not run tests:\n{exc}")

    # ── Misc ──────────────────────────────────────────────────────────────────

    def _clear_panes(self) -> None:
        self._set_text(self._vb6_text, "")
        self._set_text(self._py_text, "")
        self.status_msg.set("Panes cleared")


# ── Scrollable popup for test output ─────────────────────────────────────────

def _show_scrollable_result(parent: tk.Tk, title: str, content: str) -> None:
    win = tk.Toplevel(parent)
    win.title(title)
    win.geometry("700x450")
    win.resizable(True, True)

    text = scrolledtext.ScrolledText(win, font=CODE_FONT, wrap=tk.WORD)
    text.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)
    text.insert("1.0", content)
    text.config(state=tk.DISABLED)

    ttk.Button(win, text="Close", command=win.destroy).pack(pady=(0, 8))
    win.grab_set()


# ── Entry points ─────────────────────────────────────────────────────────────

def run_gui() -> None:
    """Launch the Tkinter GUI application. Blocks until the window is closed."""
    root = tk.Tk()
    MigrationApp(root)
    root.mainloop()


# Backward-compatible alias used in older versions of main.py
launch_gui = run_gui
