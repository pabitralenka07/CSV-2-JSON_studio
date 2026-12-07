"""Desktop GUI for CSV2JSON & JSON2CSV built with pure-Python Tkinter."""

from __future__ import annotations

import os
import platform
import subprocess
import tkinter as tk
from tkinter import filedialog, ttk
from typing import Any

from converter import (
    ConversionError,
    csv_to_json,
    json_to_csv,
    parse_csv,
    parse_json,
    prettify_json,
)
from file_ops import FileOperationError, read_text_file, write_text_file

SAMPLE_CSV = """id,name,email,role,active,score
101,Alice Johnson,alice@example.com,Engineer,true,98.5
102,"Bob ""Bobby"" Smith",bob@example.com,"Product, Lead",true,91.0
103,Charlie Davis,charlie@example.com,Designer,false,87.25
104,Dana Lee,dana@example.com,"Data Scientist",true,95"""

THEMES: dict[str, dict[str, str]] = {
    "dark": {
        "bg": "#0f172a",
        "surface": "#1e293b",
        "surface_alt": "#162032",
        "border": "#334155",
        "fg": "#f1f5f9",
        "muted": "#94a3b8",
        "editor_bg": "#0b1120",
        "editor_fg": "#e2e8f0",
        "editor_sel": "#2563eb",
        "accent": "#3b82f6",
        "accent_hover": "#2563eb",
        "accent_fg": "#ffffff",
        "secondary_bg": "#334155",
        "secondary_hover": "#475569",
        "warn_bg": "#451a03",
        "warn_border": "#f59e0b",
        "warn_fg": "#fde68a",
        "err_bg": "#450a0a",
        "err_border": "#ef4444",
        "err_fg": "#fecaca",
        "ok_bg": "#052e16",
        "ok_border": "#22c55e",
        "ok_fg": "#bbf7d0",
        "info_bg": "#172554",
        "info_border": "#3b82f6",
        "info_fg": "#bfdbfe",
        "tree_even": "#0f172a",
        "tree_odd": "#162032",
    },
    "light": {
        "bg": "#f8fafc",
        "surface": "#ffffff",
        "surface_alt": "#f1f5f9",
        "border": "#cbd5e1",
        "fg": "#0f172a",
        "muted": "#64748b",
        "editor_bg": "#ffffff",
        "editor_fg": "#0f172a",
        "editor_sel": "#bfdbfe",
        "accent": "#2563eb",
        "accent_hover": "#1d4ed8",
        "accent_fg": "#ffffff",
        "secondary_bg": "#e2e8f0",
        "secondary_hover": "#cbd5e1",
        "warn_bg": "#fef3c7",
        "warn_border": "#d97706",
        "warn_fg": "#92400e",
        "err_bg": "#fee2e2",
        "err_border": "#dc2626",
        "err_fg": "#991b1b",
        "ok_bg": "#dcfce7",
        "ok_border": "#16a34a",
        "ok_fg": "#166534",
        "info_bg": "#dbeafe",
        "info_border": "#2563eb",
        "info_fg": "#1e40af",
        "tree_even": "#ffffff",
        "tree_odd": "#f8fafc",
    },
}

DELIMITER_OPTIONS: dict[str, str] = {
    "Comma (,)": ",",
    "Semicolon (;)": ";",
    "Tab (\\t)": "\t",
    "Pipe (|)": "|",
}

INDENT_OPTIONS: dict[str, int | None] = {
    "2 spaces": 2,
    "4 spaces": 4,
    "Minified": None,
}


class Csv2JsonApp:
    """Main Tkinter desktop application for CSV <-> JSON conversion."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("CSV2JSON Studio — Pure Python Converter")
        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        win_w = min(1260, max(900, screen_w - 80))
        win_h = min(820, max(620, screen_h - 100))
        pos_x = max(0, (screen_w - win_w) // 2)
        pos_y = max(24, (screen_h - win_h) // 2)
        self.root.geometry(f"{win_w}x{win_h}+{pos_x}+{pos_y}")
        self.root.minsize(900, 600)

        self.theme_name = "dark"
        self.style = ttk.Style(self.root)
        self.style.theme_use("clam")

        self.csv_path_var = tk.StringVar()
        self.json_path_var = tk.StringVar()
        self.delimiter_var = tk.StringVar(value="Comma (,)")
        self.indent_var = tk.StringVar(value="2 spaces")
        self.infer_types_var = tk.BooleanVar(value=True)

        self.csv_meta_var = tk.StringVar(value="0 chars · Ln 1, Col 1")
        self.json_meta_var = tk.StringVar(value="0 chars · Ln 1, Col 1")
        self.status_var = tk.StringVar(value="Ready — Paste CSV or JSON, or open a local file.")
        self.banner_msg_var = tk.StringVar(value="")

        self._last_headers: list[str] = []
        self._last_rows: list[dict[str, Any]] = []
        self._sort_reverse: dict[str, bool] = {}

        self._build_ui()
        self._bind_shortcuts()
        self.apply_theme()

    # ------------------------------------------------------------------
    # UI Construction
    # ------------------------------------------------------------------

    def _build_ui(self) -> None:
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(3, weight=1)

        # Header / Brand Bar
        self.header_frame = tk.Frame(self.root, padx=16, pady=10)
        self.header_frame.grid(row=0, column=0, sticky="ew")
        self.header_frame.columnconfigure(1, weight=1)

        self.title_label = tk.Label(
            self.header_frame,
            text="CSV2JSON Studio",
            font=("TkDefaultFont", 16, "bold"),
        )
        self.title_label.grid(row=0, column=0, sticky="w")

        self.subtitle_label = tk.Label(
            self.header_frame,
            text="Pure-Python RFC 4180 CSV & Flat JSON Converter (No conversion libraries)",
            font=("TkDefaultFont", 10),
        )
        self.subtitle_label.grid(row=0, column=1, sticky="w", padx=(12, 0))

        self.theme_btn = ttk.Button(
            self.header_frame,
            text="Light Mode",
            command=self.toggle_theme,
            style="Secondary.TButton",
            cursor="hand2",
        )
        self.theme_btn.grid(row=0, column=2, sticky="e")

        # Main Action & Options Toolbar
        self.toolbar_frame = tk.Frame(self.root, padx=16, pady=8)
        self.toolbar_frame.grid(row=1, column=0, sticky="ew")

        self.convert_to_json_btn = ttk.Button(
            self.toolbar_frame,
            text="Convert to JSON →",
            command=self.on_convert_to_json,
            style="Primary.TButton",
            cursor="hand2",
        )
        self.convert_to_json_btn.pack(side="left", padx=(0, 8))

        self.convert_to_csv_btn = ttk.Button(
            self.toolbar_frame,
            text="← Convert to CSV",
            command=self.on_convert_to_csv,
            style="Primary.TButton",
            cursor="hand2",
        )
        self.convert_to_csv_btn.pack(side="left", padx=(0, 8))

        self.clear_btn = ttk.Button(
            self.toolbar_frame,
            text="Clear",
            command=self.on_clear,
            style="Secondary.TButton",
            cursor="hand2",
        )
        self.clear_btn.pack(side="left", padx=(0, 8))

        self.sample_btn = ttk.Button(
            self.toolbar_frame,
            text="Load Sample",
            command=self.on_load_sample,
            style="Secondary.TButton",
            cursor="hand2",
        )
        self.sample_btn.pack(side="left", padx=(0, 16))

        # Options on right side of toolbar
        self.opts_frame = tk.Frame(self.toolbar_frame)
        self.opts_frame.pack(side="right")

        self.delim_lbl = tk.Label(self.opts_frame, text="Delimiter:")
        self.delim_lbl.pack(side="left", padx=(0, 4))
        self.delim_combo = ttk.Combobox(
            self.opts_frame,
            textvariable=self.delimiter_var,
            values=list(DELIMITER_OPTIONS.keys()),
            state="readonly",
            width=13,
        )
        self.delim_combo.pack(side="left", padx=(0, 12))

        self.indent_lbl = tk.Label(self.opts_frame, text="JSON Indent:")
        self.indent_lbl.pack(side="left", padx=(0, 4))
        self.indent_combo = ttk.Combobox(
            self.opts_frame,
            textvariable=self.indent_var,
            values=list(INDENT_OPTIONS.keys()),
            state="readonly",
            width=10,
        )
        self.indent_combo.pack(side="left", padx=(0, 12))

        self.infer_chk = ttk.Checkbutton(
            self.opts_frame,
            text="Infer Types",
            variable=self.infer_types_var,
            style="App.TCheckbutton",
        )
        self.infer_chk.pack(side="left")

        # Inline Notification Banner (hidden until needed)
        self.banner_container = tk.Frame(self.root, padx=16)
        self.banner_container.grid(row=2, column=0, sticky="ew")
        self.banner_container.columnconfigure(0, weight=1)

        self.banner_frame = tk.Frame(self.banner_container, padx=12, pady=8, highlightthickness=1)
        self.banner_frame.columnconfigure(0, weight=1)
        self.banner_label = tk.Label(
            self.banner_frame,
            textvariable=self.banner_msg_var,
            anchor="w",
            justify="left",
            wraplength=1100,
            font=("TkDefaultFont", 10, "bold"),
        )
        self.banner_label.grid(row=0, column=0, sticky="ew")
        self.banner_close_btn = tk.Button(
            self.banner_frame,
            text="✕",
            command=self.hide_banner,
            relief="flat",
            padx=6,
            pady=0,
            cursor="hand2",
        )
        self.banner_close_btn.grid(row=0, column=1, sticky="e", padx=(8, 0))
        self.banner_frame.grid_remove()

        # Notebook with Editors View & Table Preview View
        self.notebook_wrap = tk.Frame(self.root, padx=16, pady=8)
        self.notebook_wrap.grid(row=3, column=0, sticky="nsew")
        self.notebook_wrap.rowconfigure(0, weight=1)
        self.notebook_wrap.columnconfigure(0, weight=1)

        self.notebook = ttk.Notebook(self.notebook_wrap)
        self.notebook.grid(row=0, column=0, sticky="nsew")

        # Tab 1: Dual Editors
        self.editors_tab = tk.Frame(self.notebook)
        self.editors_tab.rowconfigure(0, weight=1)
        self.editors_tab.columnconfigure(0, weight=1)
        self.notebook.add(self.editors_tab, text="  CSV & JSON Editors  ")

        self.paned = ttk.PanedWindow(self.editors_tab, orient="horizontal")
        self.paned.grid(row=0, column=0, sticky="nsew", padx=2, pady=6)

        self._build_csv_panel()
        self._build_json_panel()

        # Tab 2: Interactive Table Preview
        self.table_tab = tk.Frame(self.notebook, padx=8, pady=8)
        self.table_tab.rowconfigure(1, weight=1)
        self.table_tab.columnconfigure(0, weight=1)
        self.notebook.add(self.table_tab, text="  Table Preview  ")

        self._build_table_tab()

        # Status Bar
        self.status_bar = tk.Frame(self.root, padx=16, pady=6)
        self.status_bar.grid(row=4, column=0, sticky="ew")
        self.status_bar.columnconfigure(0, weight=1)

        self.status_label = tk.Label(
            self.status_bar,
            textvariable=self.status_var,
            anchor="w",
            font=("TkDefaultFont", 10),
        )
        self.status_label.grid(row=0, column=0, sticky="w")

        shortcut_hint = (
            "⌘+Enter: CSV→JSON · ⌘+⇧+C: JSON→CSV · ⌘+K: Clear"
            if platform.system() == "Darwin"
            else "Ctrl+Enter: CSV→JSON · Ctrl+Shift+C: JSON→CSV · Ctrl+K: Clear"
        )
        self.shortcut_label = tk.Label(
            self.status_bar,
            text=shortcut_hint,
            anchor="e",
            font=("TkDefaultFont", 9),
        )
        self.shortcut_label.grid(row=0, column=1, sticky="e")

    def _build_csv_panel(self) -> None:
        self.csv_panel = tk.Frame(self.paned, padx=10, pady=10, highlightthickness=1)
        self.csv_panel.rowconfigure(2, weight=1)
        self.csv_panel.columnconfigure(0, weight=1)
        self.paned.add(self.csv_panel, weight=1)

        # Panel Header
        header = tk.Frame(self.csv_panel)
        header.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        header.columnconfigure(0, weight=1)

        self.csv_title = tk.Label(header, text="CSV", font=("TkDefaultFont", 12, "bold"))
        self.csv_title.grid(row=0, column=0, sticky="w")

        self.csv_copy_btn = ttk.Button(
            header,
            text="Copy CSV",
            command=lambda: self._copy_text(self.csv_text, "CSV"),
            style="Secondary.TButton",
            cursor="hand2",
        )
        self.csv_copy_btn.grid(row=0, column=1, sticky="e")

        # CSV Local File Bar (Bonus Feature)
        file_bar = tk.Frame(self.csv_panel)
        file_bar.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        file_bar.columnconfigure(0, weight=1)

        self.csv_path_entry = tk.Entry(file_bar, textvariable=self.csv_path_var)
        self.csv_path_entry.grid(row=0, column=0, sticky="ew", padx=(0, 6), ipady=4)

        self.csv_browse_btn = ttk.Button(
            file_bar,
            text="Browse...",
            command=self.on_browse_csv,
            style="Secondary.TButton",
            cursor="hand2",
        )
        self.csv_browse_btn.grid(row=0, column=1, padx=(0, 4))

        self.csv_open_btn = ttk.Button(
            file_bar,
            text="Open CSV",
            command=self.on_open_csv,
            style="Secondary.TButton",
            cursor="hand2",
        )
        self.csv_open_btn.grid(row=0, column=2, padx=(0, 4))

        self.csv_save_btn = ttk.Button(
            file_bar,
            text="Save CSV",
            command=self.on_save_csv,
            style="Secondary.TButton",
            cursor="hand2",
        )
        self.csv_save_btn.grid(row=0, column=3)

        # CSV Text Box with Scrollbars
        editor_wrap = tk.Frame(self.csv_panel)
        editor_wrap.grid(row=2, column=0, sticky="nsew")
        editor_wrap.rowconfigure(0, weight=1)
        editor_wrap.columnconfigure(0, weight=1)

        self.csv_text = tk.Text(
            editor_wrap,
            wrap="none",
            undo=True,
            font=("Menlo" if platform.system() == "Darwin" else "Consolas", 11),
            padx=8,
            pady=8,
            relief="flat",
            highlightthickness=1,
        )
        self.csv_text.grid(row=0, column=0, sticky="nsew")

        csv_ysb = ttk.Scrollbar(editor_wrap, orient="vertical", command=self.csv_text.yview)
        csv_ysb.grid(row=0, column=1, sticky="ns")
        csv_xsb = ttk.Scrollbar(editor_wrap, orient="horizontal", command=self.csv_text.xview)
        csv_xsb.grid(row=1, column=0, sticky="ew")
        self.csv_text.configure(yscrollcommand=csv_ysb.set, xscrollcommand=csv_xsb.set)

        self.csv_text.bind("<KeyRelease>", lambda _e: self._update_editor_meta("csv"))
        self.csv_text.bind("<ButtonRelease-1>", lambda _e: self._update_editor_meta("csv"))

        # Footer meta
        self.csv_meta_label = tk.Label(
            self.csv_panel,
            textvariable=self.csv_meta_var,
            anchor="w",
            font=("TkDefaultFont", 9),
        )
        self.csv_meta_label.grid(row=3, column=0, sticky="ew", pady=(6, 0))

    def _build_json_panel(self) -> None:
        self.json_panel = tk.Frame(self.paned, padx=10, pady=10, highlightthickness=1)
        self.json_panel.rowconfigure(2, weight=1)
        self.json_panel.columnconfigure(0, weight=1)
        self.paned.add(self.json_panel, weight=1)

        # Panel Header
        header = tk.Frame(self.json_panel)
        header.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        header.columnconfigure(0, weight=1)

        self.json_title = tk.Label(header, text="JSON", font=("TkDefaultFont", 12, "bold"))
        self.json_title.grid(row=0, column=0, sticky="w")

        btn_group = tk.Frame(header)
        btn_group.grid(row=0, column=1, sticky="e")

        self.json_fmt_btn = ttk.Button(
            btn_group,
            text="Format",
            command=lambda: self._format_json_box(minified=False),
            style="Secondary.TButton",
            cursor="hand2",
        )
        self.json_fmt_btn.pack(side="left", padx=(0, 4))

        self.json_min_btn = ttk.Button(
            btn_group,
            text="Minify",
            command=lambda: self._format_json_box(minified=True),
            style="Secondary.TButton",
            cursor="hand2",
        )
        self.json_min_btn.pack(side="left", padx=(0, 4))

        self.json_copy_btn = ttk.Button(
            btn_group,
            text="Copy JSON",
            command=lambda: self._copy_text(self.json_text, "JSON"),
            style="Secondary.TButton",
            cursor="hand2",
        )
        self.json_copy_btn.pack(side="left")

        # JSON Local File Bar (Bonus Feature)
        file_bar = tk.Frame(self.json_panel)
        file_bar.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        file_bar.columnconfigure(0, weight=1)

        self.json_path_entry = tk.Entry(file_bar, textvariable=self.json_path_var)
        self.json_path_entry.grid(row=0, column=0, sticky="ew", padx=(0, 6), ipady=4)

        self.json_browse_btn = ttk.Button(
            file_bar,
            text="Browse...",
            command=self.on_browse_json,
            style="Secondary.TButton",
            cursor="hand2",
        )
        self.json_browse_btn.grid(row=0, column=1, padx=(0, 4))

        self.json_open_btn = ttk.Button(
            file_bar,
            text="Open JSON",
            command=self.on_open_json,
            style="Secondary.TButton",
            cursor="hand2",
        )
        self.json_open_btn.grid(row=0, column=2, padx=(0, 4))

        self.json_save_btn = ttk.Button(
            file_bar,
            text="Save JSON",
            command=self.on_save_json,
            style="Secondary.TButton",
            cursor="hand2",
        )
        self.json_save_btn.grid(row=0, column=3)

        # JSON Text Box with Scrollbars
        editor_wrap = tk.Frame(self.json_panel)
        editor_wrap.grid(row=2, column=0, sticky="nsew")
        editor_wrap.rowconfigure(0, weight=1)
        editor_wrap.columnconfigure(0, weight=1)

        self.json_text = tk.Text(
            editor_wrap,
            wrap="none",
            undo=True,
            font=("Menlo" if platform.system() == "Darwin" else "Consolas", 11),
            padx=8,
            pady=8,
            relief="flat",
            highlightthickness=1,
        )
        self.json_text.grid(row=0, column=0, sticky="nsew")

        json_ysb = ttk.Scrollbar(editor_wrap, orient="vertical", command=self.json_text.yview)
        json_ysb.grid(row=0, column=1, sticky="ns")
        json_xsb = ttk.Scrollbar(editor_wrap, orient="horizontal", command=self.json_text.xview)
        json_xsb.grid(row=1, column=0, sticky="ew")
        self.json_text.configure(yscrollcommand=json_ysb.set, xscrollcommand=json_xsb.set)

        self.json_text.bind("<KeyRelease>", lambda _e: self._update_editor_meta("json"))
        self.json_text.bind("<ButtonRelease-1>", lambda _e: self._update_editor_meta("json"))

        # Footer meta
        self.json_meta_label = tk.Label(
            self.json_panel,
            textvariable=self.json_meta_var,
            anchor="w",
            font=("TkDefaultFont", 9),
        )
        self.json_meta_label.grid(row=3, column=0, sticky="ew", pady=(6, 0))

    def _build_table_tab(self) -> None:
        top_bar = tk.Frame(self.table_tab)
        top_bar.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        top_bar.columnconfigure(2, weight=1)

        self.preview_csv_btn = ttk.Button(
            top_bar,
            text="Preview from CSV",
            command=self._preview_from_csv,
            style="Secondary.TButton",
            cursor="hand2",
        )
        self.preview_csv_btn.grid(row=0, column=0, padx=(0, 6))

        self.preview_json_btn = ttk.Button(
            top_bar,
            text="Preview from JSON",
            command=self._preview_from_json,
            style="Secondary.TButton",
            cursor="hand2",
        )
        self.preview_json_btn.grid(row=0, column=1, padx=(0, 12))

        self.table_info_label = tk.Label(
            top_bar,
            text="Convert CSV or JSON (or click a preview button) to inspect rows here. Click column headers to sort.",
            anchor="w",
            font=("TkDefaultFont", 10),
        )
        self.table_info_label.grid(row=0, column=2, sticky="ew")

        tree_wrap = tk.Frame(self.table_tab)
        tree_wrap.grid(row=1, column=0, sticky="nsew")
        tree_wrap.rowconfigure(0, weight=1)
        tree_wrap.columnconfigure(0, weight=1)

        self.tree = ttk.Treeview(tree_wrap, show="headings")
        self.tree.grid(row=0, column=0, sticky="nsew")

        ysb = ttk.Scrollbar(tree_wrap, orient="vertical", command=self.tree.yview)
        ysb.grid(row=0, column=1, sticky="ns")
        xsb = ttk.Scrollbar(tree_wrap, orient="horizontal", command=self.tree.xview)
        xsb.grid(row=1, column=0, sticky="ew")
        self.tree.configure(yscrollcommand=ysb.set, xscrollcommand=xsb.set)

    # ------------------------------------------------------------------
    # Shortcuts & Theme
    # ------------------------------------------------------------------

    def _bind_shortcuts(self) -> None:
        mod = "Command" if platform.system() == "Darwin" else "Control"
        self.root.bind(f"<{mod}-Return>", lambda _e: self.on_convert_to_json())
        self.root.bind(f"<{mod}-Shift-J>", lambda _e: self.on_convert_to_json())
        self.root.bind(f"<{mod}-Shift-C>", lambda _e: self.on_convert_to_csv())
        self.root.bind(f"<{mod}-k>", lambda _e: self.on_clear())

    def toggle_theme(self) -> None:
        self.theme_name = "light" if self.theme_name == "dark" else "dark"
        self.theme_btn.configure(text="Dark Mode" if self.theme_name == "light" else "Light Mode")
        self.apply_theme()

    def apply_theme(self) -> None:
        t = THEMES[self.theme_name]
        self.root.configure(bg=t["bg"])

        for frame in (
            self.header_frame,
            self.toolbar_frame,
            self.opts_frame,
            self.banner_container,
            self.notebook_wrap,
            self.editors_tab,
            self.table_tab,
            self.status_bar,
        ):
            frame.configure(bg=t["bg"])

        for panel in (self.csv_panel, self.json_panel):
            panel.configure(bg=t["surface"], highlightbackground=t["border"], highlightcolor=t["border"])
            for child in panel.winfo_children():
                if isinstance(child, tk.Frame):
                    child.configure(bg=t["surface"])
                    for sub in child.winfo_children():
                        if isinstance(sub, tk.Frame):
                            sub.configure(bg=t["surface"])

        for lbl in (self.title_label, self.csv_title, self.json_title, self.delim_lbl, self.indent_lbl):
            bg = t["surface"] if lbl in (self.csv_title, self.json_title) else t["bg"]
            lbl.configure(bg=bg, fg=t["fg"])

        for lbl in (self.subtitle_label, self.status_label, self.shortcut_label, self.table_info_label):
            lbl.configure(bg=t["bg"], fg=t["muted"])

        for lbl in (self.csv_meta_label, self.json_meta_label):
            lbl.configure(bg=t["surface"], fg=t["muted"])

        self.style.configure(
            "Primary.TButton",
            background=t["accent"],
            foreground=t["accent_fg"],
            borderwidth=0,
            focusthickness=0,
            padding=[14, 7],
            font=("TkDefaultFont", 11, "bold"),
        )
        self.style.map(
            "Primary.TButton",
            background=[("active", t["accent_hover"]), ("pressed", t["accent_hover"])],
            foreground=[("active", t["accent_fg"])],
        )

        self.style.configure(
            "Secondary.TButton",
            background=t["secondary_bg"],
            foreground=t["fg"],
            borderwidth=0,
            focusthickness=0,
            padding=[10, 5],
            font=("TkDefaultFont", 10),
        )
        self.style.map(
            "Secondary.TButton",
            background=[("active", t["secondary_hover"]), ("pressed", t["secondary_hover"])],
            foreground=[("active", t["fg"])],
        )

        self.style.configure(
            "App.TCheckbutton",
            background=t["bg"],
            foreground=t["fg"],
            indicatorcolor=t["surface"],
            padding=[4, 2],
        )
        self.style.map(
            "App.TCheckbutton",
            background=[("active", t["bg"])],
            foreground=[("active", t["fg"])],
            indicatorcolor=[("selected", t["accent"])],
        )

        # Entries & Text editors
        for entry in (self.csv_path_entry, self.json_path_entry):
            entry.configure(
                bg=t["editor_bg"],
                fg=t["editor_fg"],
                insertbackground=t["fg"],
                relief="flat",
                highlightthickness=1,
                highlightbackground=t["border"],
                highlightcolor=t["accent"],
            )

        for editor in (self.csv_text, self.json_text):
            editor.configure(
                bg=t["editor_bg"],
                fg=t["editor_fg"],
                insertbackground=t["fg"],
                selectbackground=t["editor_sel"],
                highlightbackground=t["border"],
                highlightcolor=t["accent"],
            )

        # TTK Styles
        self.style.configure("TNotebook", background=t["bg"], borderwidth=0)
        self.style.configure(
            "TNotebook.Tab",
            background=t["secondary_bg"],
            foreground=t["fg"],
            padding=[12, 6],
        )
        self.style.map(
            "TNotebook.Tab",
            background=[("selected", t["surface"])],
            foreground=[("selected", t["fg"])],
        )
        self.style.configure("TPanedwindow", background=t["bg"])
        self.style.configure(
            "TCombobox",
            fieldbackground=t["surface"],
            background=t["secondary_bg"],
            foreground=t["fg"],
            arrowcolor=t["fg"],
        )
        self.style.configure(
            "Treeview",
            background=t["editor_bg"],
            fieldbackground=t["editor_bg"],
            foreground=t["editor_fg"],
            rowheight=26,
            borderwidth=0,
        )
        self.style.configure(
            "Treeview.Heading",
            background=t["surface_alt"],
            foreground=t["fg"],
            relief="flat",
        )
        self.style.map("Treeview", background=[("selected", t["accent"])])
        self.tree.tag_configure("even", background=t["tree_even"])
        self.tree.tag_configure("odd", background=t["tree_odd"])

    # ------------------------------------------------------------------
    # Banner & Editor Helpers
    # ------------------------------------------------------------------

    def show_banner(self, message: str, level: str = "warning") -> None:
        t = THEMES[self.theme_name]
        palette = {
            "warning": (t["warn_bg"], t["warn_border"], t["warn_fg"]),
            "error": (t["err_bg"], t["err_border"], t["err_fg"]),
            "success": (t["ok_bg"], t["ok_border"], t["ok_fg"]),
            "info": (t["info_bg"], t["info_border"], t["info_fg"]),
        }
        bg, border, fg = palette.get(level, palette["info"])
        self.banner_frame.configure(bg=bg, highlightbackground=border, highlightcolor=border)
        self.banner_label.configure(bg=bg, fg=fg)
        self.banner_close_btn.configure(bg=bg, fg=fg, activebackground=border, activeforeground=fg)
        self.banner_msg_var.set(message)
        self.banner_frame.grid(row=0, column=0, sticky="ew", pady=(0, 4))

    def hide_banner(self) -> None:
        self.banner_frame.grid_remove()
        self.banner_msg_var.set("")

    def _get_text(self, widget: tk.Text) -> str:
        return widget.get("1.0", "end-1c")

    def _set_text(self, widget: tk.Text, value: str, kind: str) -> None:
        widget.delete("1.0", "end")
        widget.insert("1.0", value)
        self._update_editor_meta(kind)

    def _update_editor_meta(self, kind: str) -> None:
        widget = self.csv_text if kind == "csv" else self.json_text
        var = self.csv_meta_var if kind == "csv" else self.json_meta_var
        text = self._get_text(widget)
        cursor = widget.index("insert").split(".")
        line_count = text.count("\n") + 1 if text else 0
        var.set(f"{len(text):,} chars · {line_count} line(s) · Ln {cursor[0]}, Col {int(cursor[1]) + 1}")

    def _selected_delimiter(self) -> str:
        return DELIMITER_OPTIONS.get(self.delimiter_var.get(), ",")

    def _selected_indent(self) -> int | None:
        return INDENT_OPTIONS.get(self.indent_var.get(), 2)

    def _copy_text(self, widget: tk.Text, kind: str) -> None:
        content = self._get_text(widget)
        if not content.strip():
            self.show_banner(f"Nothing to copy: the {kind} text box is empty.", level="warning")
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(content)
        self.status_var.set(f"Copied {kind} text ({len(content):,} characters) to clipboard.")
        self.show_banner(f"Copied {kind} content to clipboard.", level="success")

    # ------------------------------------------------------------------
    # Conversion Actions
    # ------------------------------------------------------------------

    def on_convert_to_json(self) -> None:
        csv_content = self._get_text(self.csv_text)
        if not csv_content.strip():
            self.show_banner("Warning: The CSV text box is empty. Enter CSV data first.", level="warning")
            self.status_var.set("Conversion aborted: CSV text box is empty.")
            return

        try:
            result = csv_to_json(
                csv_content,
                delimiter=self._selected_delimiter(),
                infer_types=self.infer_types_var.get(),
                indent=self._selected_indent(),
            )
        except ConversionError as exc:
            self.show_banner(f"Warning: {exc}", level="error")
            self.status_var.set("CSV validation failed.")
            return

        self._set_text(self.json_text, result.text, "json")
        self._populate_table(result.headers, result.rows)
        msg = f"Converted {result.row_count} row(s) and {result.column_count} column(s) from CSV to JSON."
        self.show_banner(msg, level="success")
        self.status_var.set(msg)

    def on_convert_to_csv(self) -> None:
        json_content = self._get_text(self.json_text)
        if not json_content.strip():
            self.show_banner("Warning: The JSON text box is empty. Enter JSON data first.", level="warning")
            self.status_var.set("Conversion aborted: JSON text box is empty.")
            return

        try:
            result = json_to_csv(
                json_content,
                delimiter=self._selected_delimiter(),
            )
        except ConversionError as exc:
            self.show_banner(f"Warning: {exc}", level="error")
            self.status_var.set("JSON validation failed.")
            return

        self._set_text(self.csv_text, result.text, "csv")
        self._populate_table(result.headers, result.rows)
        msg = f"Converted {result.row_count} record(s) and {result.column_count} column(s) from JSON to CSV."
        self.show_banner(msg, level="success")
        self.status_var.set(msg)

    def _format_json_box(self, *, minified: bool) -> None:
        json_content = self._get_text(self.json_text)
        if not json_content.strip():
            self.show_banner("Warning: The JSON text box is empty.", level="warning")
            return
        try:
            indent = None if minified else (self._selected_indent() or 2)
            formatted = prettify_json(json_content, indent=indent)
        except ConversionError as exc:
            self.show_banner(f"Warning: {exc}", level="error")
            return
        self._set_text(self.json_text, formatted, "json")
        mode = "minified" if minified else "formatted"
        self.status_var.set(f"JSON {mode} successfully.")
        self.hide_banner()

    def on_clear(self) -> None:
        self._set_text(self.csv_text, "", "csv")
        self._set_text(self.json_text, "", "json")
        self._populate_table([], [])
        self.hide_banner()
        self.status_var.set("Cleared both CSV and JSON text boxes.")

    def on_load_sample(self) -> None:
        self._set_text(self.csv_text, SAMPLE_CSV, "csv")
        self.on_convert_to_json()

    # ------------------------------------------------------------------
    # Table Preview Actions
    # ------------------------------------------------------------------

    def _preview_from_csv(self) -> None:
        text = self._get_text(self.csv_text)
        if not text.strip():
            self.show_banner("Warning: The CSV text box is empty.", level="warning")
            return
        try:
            headers, raw_rows = parse_csv(text, delimiter=self._selected_delimiter())
            rows = [dict(zip(headers, r)) for r in raw_rows]
        except ConversionError as exc:
            self.show_banner(f"Warning: {exc}", level="error")
            return
        self._populate_table(headers, rows)
        self.hide_banner()
        self.status_var.set(f"Previewing {len(rows)} row(s) from CSV.")

    def _preview_from_json(self) -> None:
        text = self._get_text(self.json_text)
        if not text.strip():
            self.show_banner("Warning: The JSON text box is empty.", level="warning")
            return
        try:
            rows = parse_json(text)
            headers: list[str] = []
            seen: set[str] = set()
            for row in rows:
                for k in row.keys():
                    if k not in seen:
                        seen.add(k)
                        headers.append(k)
        except ConversionError as exc:
            self.show_banner(f"Warning: {exc}", level="error")
            return
        self._populate_table(headers, rows)
        self.hide_banner()
        self.status_var.set(f"Previewing {len(rows)} record(s) from JSON.")

    def _populate_table(self, headers: list[str], rows: list[dict[str, Any]]) -> None:
        self._last_headers = list(headers)
        self._last_rows = list(rows)
        self._sort_reverse.clear()

        for item in self.tree.get_children():
            self.tree.delete(item)

        self.tree["columns"] = headers
        for col in headers:
            self.tree.heading(col, text=col, command=lambda c=col: self._sort_table_by(c))
            self.tree.column(col, width=150, minwidth=80, stretch=True)

        for idx, row in enumerate(rows):
            tag = "even" if idx % 2 == 0 else "odd"
            values = [self._display_cell(row.get(h, "")) for h in headers]
            self.tree.insert("", "end", values=values, tags=(tag,))

        if headers:
            self.table_info_label.configure(
                text=f"Showing {len(rows)} row(s) × {len(headers)} column(s). Click any column header to sort."
            )
        else:
            self.table_info_label.configure(
                text="Convert CSV or JSON (or click a preview button) to inspect rows here."
            )

    def _display_cell(self, val: Any) -> str:
        if val is None:
            return "null"
        if isinstance(val, bool):
            return "true" if val else "false"
        return str(val)

    def _sort_table_by(self, col: str) -> None:
        if not self._last_rows:
            return
        reverse = self._sort_reverse.get(col, False)

        def sort_key(row: dict[str, Any]) -> tuple[int, Any]:
            val = row.get(col, "")
            if val is None or val == "":
                return (2, "")
            if isinstance(val, (int, float)) and not isinstance(val, bool):
                return (0, float(val))
            text = str(val)
            try:
                return (0, float(text))
            except ValueError:
                return (1, text.lower())

        sorted_rows = sorted(self._last_rows, key=sort_key, reverse=reverse)
        self._sort_reverse[col] = not reverse
        headers = self._last_headers
        self._populate_table(headers, sorted_rows)
        self._sort_reverse[col] = not reverse

    # ------------------------------------------------------------------
    # Local File Operations (Bonus Features)
    # ------------------------------------------------------------------

    def on_browse_csv(self) -> None:
        chosen = filedialog.askopenfilename(
            title="Select CSV File",
            filetypes=[("CSV files", "*.csv *.tsv *.txt"), ("All files", "*.*")],
        )
        if chosen:
            self.csv_path_var.set(chosen)
            self.on_open_csv()

    def on_open_csv(self) -> None:
        path_str = self.csv_path_var.get()
        try:
            content = read_text_file(path_str, "CSV")
        except FileOperationError as exc:
            self.show_banner(f"Warning: {exc}", level="error")
            self.status_var.set("Failed to open CSV file.")
            return
        self._set_text(self.csv_text, content, "csv")
        msg = f"Loaded CSV file: {path_str.strip()}"
        self.show_banner(msg, level="success")
        self.status_var.set(msg)

    def on_save_csv(self) -> None:
        path_str = self.csv_path_var.get()
        content = self._get_text(self.csv_text)
        try:
            saved_path = write_text_file(path_str, content, "CSV")
        except FileOperationError as exc:
            self.show_banner(f"Warning: {exc}", level="error")
            self.status_var.set("Failed to save CSV file.")
            return
        msg = f"Saved CSV file to: {saved_path}"
        self.show_banner(msg, level="success")
        self.status_var.set(msg)

    def on_browse_json(self) -> None:
        chosen = filedialog.askopenfilename(
            title="Select JSON File",
            filetypes=[("JSON files", "*.json *.txt"), ("All files", "*.*")],
        )
        if chosen:
            self.json_path_var.set(chosen)
            self.on_open_json()

    def on_open_json(self) -> None:
        path_str = self.json_path_var.get()
        try:
            content = read_text_file(path_str, "JSON")
        except FileOperationError as exc:
            self.show_banner(f"Warning: {exc}", level="error")
            self.status_var.set("Failed to open JSON file.")
            return
        self._set_text(self.json_text, content, "json")
        msg = f"Loaded JSON file: {path_str.strip()}"
        self.show_banner(msg, level="success")
        self.status_var.set(msg)

    def on_save_json(self) -> None:
        path_str = self.json_path_var.get()
        content = self._get_text(self.json_text)
        try:
            saved_path = write_text_file(path_str, content, "JSON")
        except FileOperationError as exc:
            self.show_banner(f"Warning: {exc}", level="error")
            self.status_var.set("Failed to save JSON file.")
            return
        msg = f"Saved JSON file to: {saved_path}"
        self.show_banner(msg, level="success")
        self.status_var.set(msg)


def _bring_to_front(root: tk.Tk) -> None:
    """Ensure the Tk window comes to the foreground on launch (especially on macOS)."""
    root.update_idletasks()
    root.deiconify()
    root.lift()
    root.attributes("-topmost", True)
    root.after(250, lambda: root.attributes("-topmost", False))
    root.focus_force()
    if platform.system() == "Darwin":
        try:
            subprocess.Popen(
                [
                    "osascript",
                    "-e",
                    f'tell application "System Events" to set frontmost of first process whose unix id is {os.getpid()} to true',
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except OSError:
            pass


def launch_gui() -> None:
    """Create and run the CSV2JSON desktop application."""
    root = tk.Tk()
    Csv2JsonApp(root)
    _bring_to_front(root)
    root.mainloop()
