"""
Hamsta Logger — Tkinter GUI.

Dark-theme, keyboard-friendly project status tracker.

@author [Hamsta-25]
TDPs
{
    time_ex 13:22:45
    date_ex 20/03/2026
    place_ex HomeToRoom
}
"""

from __future__ import annotations

import sys

# ── Script-invocation guard ────────────────────────────────────────────────
# When invoked as `python src/logger/gui.py` (or via an absolute-path
# Start-Process call), Python sets __package__=None which breaks all the
# package-relative imports below. We detect this, splice the src/ directory
# onto sys.path, and re-import the module correctly. This makes ALL of the
# following invocation styles work identically:
#   python src/logger/gui.py          <- direct script
#   python -m logger.gui              <- module invocation from src/
#   Start-Process python gui.py       <- PS launcher
#   hamsta-logger-gui                 <- installed entry point
if __name__ == "__main__" and __package__ in (None, ""):
    from pathlib import Path as _P
    _src = str(_P(__file__).resolve().parent.parent)
    if _src not in sys.path:
        sys.path.insert(0, _src)
    from logger.gui import launch as _launch
    _launch()
    raise SystemExit(0)
# ──────────────────────────────────────────────────────────────────────────

import functools
import traceback
import tkinter as tk
import tkinter.font as tkfont
import tkinter.messagebox as messagebox
import tkinter.simpledialog as simpledialog
import tkinter.ttk as ttk
from datetime import datetime
from typing import Callable, List, Optional

from .config import Config
from .core import LoggerCore
from .models import Phase, Project, Risk


# ── Palette ─────────────────────────────────────────────────────────────────

BG_BASE     = "#0d1117"
BG_SURFACE  = "#161b22"
BG_ELEVATED = "#21262d"
BORDER      = "#30363d"

ACCENT      = "#58a6ff"
SUCCESS     = "#3fb950"
WARNING     = "#d29922"
DANGER      = "#f85149"
PURPLE      = "#bc8cff"

TEXT        = "#e6edf3"
TEXT_MUTED  = "#8b949e"
TEXT_DIM    = "#484f58"

STATUS_COL = {
    "Complete":    SUCCESS,
    "In Progress": WARNING,
    "Not Started": TEXT_MUTED,
    "Blocked":     DANGER,
}

PRIORITY_COL = {
    "Critical": DANGER,
    "High":     WARNING,
    "Medium":   ACCENT,
    "Low":      SUCCESS,
}

RISK_COL = {
    "HIGH":   DANGER,
    "MEDIUM": WARNING,
    "LOW":    SUCCESS,
}

CATEGORY_COL = {
    "General":  ACCENT,
    "Session":  PURPLE,
    "Admin":    WARNING,
    "Risk":     DANGER,
    "Personal": SUCCESS,
    "Travel":   "#79c0ff",
}

PAD = 8


# ── Action-guard decorator ───────────────────────────────────────────────────

def _guarded(method):
    """Catch unhandled exceptions in GUI actions, show a messagebox, log to stderr."""
    @functools.wraps(method)
    def _wrapper(self: "HamstaLoggerApp", *args, **kwargs):
        try:
            return method(self, *args, **kwargs)
        except Exception as exc:
            messagebox.showerror(
                "Hamsta Logger - Error",
                f"{type(exc).__name__}: {exc}\n\nSee terminal for full traceback.",
                parent=self._root,
            )
            traceback.print_exc()
    return _wrapper


# ── Reusable widget helpers ──────────────────────────────────────────────────

def _label(parent, text: str, fg: str = TEXT, bg: str = BG_SURFACE,
           font=None, **kw) -> tk.Label:
    return tk.Label(parent, text=text, fg=fg, bg=bg, font=font, **kw)


def _btn(parent, text: str, cmd: Callable, bg: str = BG_ELEVATED,
         fg: str = TEXT, active_bg: str = ACCENT, **kw) -> tk.Button:
    b = tk.Button(
        parent, text=text, command=cmd,
        bg=bg, fg=fg,
        activebackground=active_bg, activeforeground=BG_BASE,
        relief="flat", cursor="hand2",
        padx=10, pady=4,
        **kw,
    )
    b.bind("<Enter>", lambda _e: b.config(bg=active_bg, fg=BG_BASE))
    b.bind("<Leave>", lambda _e: b.config(bg=bg, fg=fg))
    return b


def _progress_canvas(parent, pct: int, width: int = 200, height: int = 14) -> tk.Canvas:
    c = tk.Canvas(parent, width=width, height=height, bg=BG_ELEVATED,
                  highlightthickness=0, bd=0)
    fill = max(0, min(width, int(width * pct / 100)))
    col = SUCCESS if pct >= 80 else WARNING if pct >= 40 else DANGER
    c.create_rectangle(0, 0, fill, height, fill=col, outline="")
    c.create_text(width // 2, height // 2, text=f"{pct}%",
                  fill=TEXT, font=("Consolas", 8))
    return c


def _separator(parent, bg: str = BORDER) -> tk.Frame:
    return tk.Frame(parent, bg=bg, height=1)


# ── Custom styled scrolled text ──────────────────────────────────────────────

class _ScrolledText(tk.Frame):
    def __init__(self, parent, height: int = 8, **kw):
        super().__init__(parent, bg=BG_SURFACE)
        self.text = tk.Text(
            self, height=height, wrap="word",
            bg=BG_ELEVATED, fg=TEXT, insertbackground=ACCENT,
            selectbackground=ACCENT, selectforeground=BG_BASE,
            relief="flat", bd=0, padx=8, pady=6,
            font=("Consolas", 11),
            **kw,
        )
        sb = ttk.Scrollbar(self, orient="vertical", command=self.text.yview)
        self.text.config(yscrollcommand=sb.set)
        self.text.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

    def get(self) -> str:
        return self.text.get("1.0", "end-1c")

    def set(self, value: str) -> None:
        self.text.delete("1.0", "end")
        self.text.insert("1.0", value)

    def clear(self) -> None:
        self.text.delete("1.0", "end")


# ── Dialogs ──────────────────────────────────────────────────────────────────

class _Dialog(tk.Toplevel):
    def __init__(self, parent, title: str, width: int = 480, height: int = 360):
        super().__init__(parent)
        self.title(title)
        self.configure(bg=BG_SURFACE)
        self.resizable(False, False)
        self.result = None
        # Centre over parent
        parent.update_idletasks()
        px, py = parent.winfo_rootx(), parent.winfo_rooty()
        pw, ph = parent.winfo_width(), parent.winfo_height()
        x = px + (pw - width) // 2
        y = py + (ph - height) // 2
        self.geometry(f"{width}x{height}+{x}+{y}")
        self.grab_set()
        self.transient(parent)


class NewProjectDialog(_Dialog):
    def __init__(self, parent):
        super().__init__(parent, "New Project", 460, 300)
        self._build()

    def _build(self):
        f = tk.Frame(self, bg=BG_SURFACE, padx=20, pady=20)
        f.pack(fill="both", expand=True)

        fields = [
            ("Project Name *", "name"),
            ("Deadline (DD/MM/YYYY)", "deadline"),
            ("Description", "description"),
        ]
        self._vars = {}
        for label, key in fields:
            _label(f, label, fg=TEXT_MUTED, bg=BG_SURFACE,
                   font=("Segoe UI", 9)).pack(anchor="w", pady=(6, 0))
            v = tk.StringVar()
            self._vars[key] = v
            tk.Entry(f, textvariable=v, bg=BG_ELEVATED, fg=TEXT,
                     insertbackground=ACCENT, relief="flat",
                     font=("Segoe UI", 11)).pack(fill="x", ipady=4)

        btns = tk.Frame(f, bg=BG_SURFACE)
        btns.pack(fill="x", pady=(16, 0))
        _btn(btns, "Create", self._ok, bg=ACCENT, fg=BG_BASE,
             active_bg=ACCENT).pack(side="right", padx=4)
        _btn(btns, "Cancel", self.destroy, bg=BG_ELEVATED).pack(side="right")

    def _ok(self):
        name = self._vars["name"].get().strip()
        if not name:
            messagebox.showwarning("Validation", "Project name is required.", parent=self)
            return
        self.result = {k: v.get().strip() for k, v in self._vars.items()}
        self.destroy()


class AddPhaseDialog(_Dialog):
    def __init__(self, parent):
        super().__init__(parent, "Add Phase", 460, 280)
        self._build()

    def _build(self):
        f = tk.Frame(self, bg=BG_SURFACE, padx=20, pady=20)
        f.pack(fill="both", expand=True)

        _label(f, "Phase Name *", fg=TEXT_MUTED, bg=BG_SURFACE,
               font=("Segoe UI", 9)).pack(anchor="w", pady=(0, 2))
        self._name = tk.StringVar()
        tk.Entry(f, textvariable=self._name, bg=BG_ELEVATED, fg=TEXT,
                 insertbackground=ACCENT, relief="flat",
                 font=("Segoe UI", 11)).pack(fill="x", ipady=4)

        _label(f, "Priority", fg=TEXT_MUTED, bg=BG_SURFACE,
               font=("Segoe UI", 9)).pack(anchor="w", pady=(10, 2))
        self._priority = tk.StringVar(value="Medium")
        cb = ttk.Combobox(f, textvariable=self._priority,
                          values=["Critical", "High", "Medium", "Low"],
                          state="readonly")
        cb.pack(fill="x", ipady=2)

        _label(f, "Target Window (e.g. Mar 6-9, 2026)", fg=TEXT_MUTED, bg=BG_SURFACE,
               font=("Segoe UI", 9)).pack(anchor="w", pady=(10, 2))
        self._window = tk.StringVar()
        tk.Entry(f, textvariable=self._window, bg=BG_ELEVATED, fg=TEXT,
                 insertbackground=ACCENT, relief="flat",
                 font=("Segoe UI", 11)).pack(fill="x", ipady=4)

        btns = tk.Frame(f, bg=BG_SURFACE)
        btns.pack(fill="x", pady=(16, 0))
        _btn(btns, "Add Phase", self._ok, bg=ACCENT, fg=BG_BASE,
             active_bg=ACCENT).pack(side="right", padx=4)
        _btn(btns, "Cancel", self.destroy).pack(side="right")

    def _ok(self):
        name = self._name.get().strip()
        if not name:
            messagebox.showwarning("Validation", "Phase name is required.", parent=self)
            return
        self.result = {
            "name":     name,
            "priority": self._priority.get(),
            "window":   self._window.get().strip(),
        }
        self.destroy()


class AddLogDialog(_Dialog):
    def __init__(self, parent, default_place: str = "HomeToRoom"):
        super().__init__(parent, "New Log Entry", 520, 420)
        self._default_place = default_place
        self._build()

    def _build(self):
        f = tk.Frame(self, bg=BG_SURFACE, padx=20, pady=14)
        f.pack(fill="both", expand=True)

        for label, key, is_combo in [
            ("Title *", "title", False),
            ("Category", "category", True),
            ("Place", "place", False),
            ("Tags (space-separated)", "tags", False),
        ]:
            _label(f, label, fg=TEXT_MUTED, bg=BG_SURFACE,
                   font=("Segoe UI", 9)).pack(anchor="w", pady=(6, 1))
            v = tk.StringVar()
            if key == "place":
                v.set(self._default_place)
            if key == "category":
                v.set("General")
            setattr(self, f"_v_{key}", v)
            if is_combo:
                cb = ttk.Combobox(f, textvariable=v,
                                  values=list(CATEGORY_COL.keys()),
                                  state="readonly")
                cb.pack(fill="x", ipady=2)
            else:
                tk.Entry(f, textvariable=v, bg=BG_ELEVATED, fg=TEXT,
                         insertbackground=ACCENT, relief="flat",
                         font=("Segoe UI", 11)).pack(fill="x", ipady=4)

        _label(f, "Content *", fg=TEXT_MUTED, bg=BG_SURFACE,
               font=("Segoe UI", 9)).pack(anchor="w", pady=(8, 1))
        self._content = _ScrolledText(f, height=5)
        self._content.pack(fill="both", expand=True)

        btns = tk.Frame(f, bg=BG_SURFACE)
        btns.pack(fill="x", pady=(10, 0))
        _btn(btns, "Save Entry", self._ok, bg=ACCENT, fg=BG_BASE,
             active_bg=ACCENT).pack(side="right", padx=4)
        _btn(btns, "Cancel", self.destroy).pack(side="right")

    def _ok(self):
        title   = self._v_title.get().strip()
        content = self._content.get().strip()
        if not title or not content:
            messagebox.showwarning("Validation", "Title and content are required.", parent=self)
            return
        self.result = {
            "title":    title,
            "content":  content,
            "category": self._v_category.get(),
            "place":    self._v_place.get().strip(),
            "tags":     self._v_tags.get().split(),
        }
        self.destroy()


class AddRiskDialog(_Dialog):
    def __init__(self, parent):
        super().__init__(parent, "Add Risk", 480, 300)
        self._build()

    def _build(self):
        f = tk.Frame(self, bg=BG_SURFACE, padx=20, pady=16)
        f.pack(fill="both", expand=True)

        _label(f, "Level", fg=TEXT_MUTED, bg=BG_SURFACE,
               font=("Segoe UI", 9)).pack(anchor="w", pady=(0, 2))
        self._level = tk.StringVar(value="MEDIUM")
        ttk.Combobox(f, textvariable=self._level,
                     values=["HIGH", "MEDIUM", "LOW"],
                     state="readonly").pack(fill="x", ipady=2)

        _label(f, "Description *", fg=TEXT_MUTED, bg=BG_SURFACE,
               font=("Segoe UI", 9)).pack(anchor="w", pady=(10, 2))
        self._desc = _ScrolledText(f, height=3)
        self._desc.pack(fill="both", expand=True)

        _label(f, "Mitigation", fg=TEXT_MUTED, bg=BG_SURFACE,
               font=("Segoe UI", 9)).pack(anchor="w", pady=(8, 2))
        self._mit = tk.StringVar()
        tk.Entry(f, textvariable=self._mit, bg=BG_ELEVATED, fg=TEXT,
                 insertbackground=ACCENT, relief="flat",
                 font=("Segoe UI", 11)).pack(fill="x", ipady=4)

        btns = tk.Frame(f, bg=BG_SURFACE)
        btns.pack(fill="x", pady=(12, 0))
        _btn(btns, "Add Risk", self._ok, bg=DANGER, fg=TEXT,
             active_bg=DANGER).pack(side="right", padx=4)
        _btn(btns, "Cancel", self.destroy).pack(side="right")

    def _ok(self):
        desc = self._desc.get().strip()
        if not desc:
            messagebox.showwarning("Validation", "Description is required.", parent=self)
            return
        self.result = {
            "level":      self._level.get(),
            "description": desc,
            "mitigation": self._mit.get().strip(),
        }
        self.destroy()


class EditPhaseDialog(_Dialog):
    def __init__(self, parent, phase: Phase):
        super().__init__(parent, f"Edit: {phase.name}", 460, 300)
        self._phase = phase
        self._build()

    def _build(self):
        f = tk.Frame(self, bg=BG_SURFACE, padx=20, pady=16)
        f.pack(fill="both", expand=True)

        _label(f, "Status", fg=TEXT_MUTED, bg=BG_SURFACE,
               font=("Segoe UI", 9)).pack(anchor="w", pady=(0, 2))
        self._status = tk.StringVar(value=self._phase.status)
        ttk.Combobox(f, textvariable=self._status,
                     values=["Not Started", "In Progress", "Complete", "Blocked"],
                     state="readonly").pack(fill="x", ipady=2)

        _label(f, "Progress (0-100)", fg=TEXT_MUTED, bg=BG_SURFACE,
               font=("Segoe UI", 9)).pack(anchor="w", pady=(10, 2))
        self._progress = tk.IntVar(value=self._phase.progress)
        scale = tk.Scale(f, variable=self._progress, from_=0, to=100,
                         orient="horizontal", bg=BG_SURFACE, fg=TEXT,
                         troughcolor=BG_ELEVATED, activebackground=ACCENT,
                         highlightthickness=0, sliderrelief="flat")
        scale.pack(fill="x")

        _label(f, "Priority", fg=TEXT_MUTED, bg=BG_SURFACE,
               font=("Segoe UI", 9)).pack(anchor="w", pady=(8, 2))
        self._priority = tk.StringVar(value=self._phase.priority)
        ttk.Combobox(f, textvariable=self._priority,
                     values=["Critical", "High", "Medium", "Low"],
                     state="readonly").pack(fill="x", ipady=2)

        btns = tk.Frame(f, bg=BG_SURFACE)
        btns.pack(fill="x", pady=(14, 0))
        _btn(btns, "Save", self._ok, bg=ACCENT, fg=BG_BASE,
             active_bg=ACCENT).pack(side="right", padx=4)
        _btn(btns, "Cancel", self.destroy).pack(side="right")

    def _ok(self):
        self.result = {
            "status":   self._status.get(),
            "progress": self._progress.get(),
            "priority": self._priority.get(),
        }
        self.destroy()


# ── Main Application ─────────────────────────────────────────────────────────

class HamstaLoggerApp:
    def __init__(self, root: tk.Tk):
        self._root = root
        self._config = Config()
        self._core   = LoggerCore(self._config)
        self._project: Optional[Project] = None

        self._setup_root()
        self._apply_style()
        self._build_ui()
        self._load_projects()
        self._start_clock()

    # ── Window setup ──────────────────────────────────────────────────────

    def _setup_root(self):
        self._root.title("Hamsta Logger — Project Status Tracker")
        w = self._config.get("window_width",  1280)
        h = self._config.get("window_height", 820)
        self._root.geometry(f"{w}x{h}")
        self._root.minsize(900, 600)
        self._root.configure(bg=BG_BASE)
        self._root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _apply_style(self):
        style = ttk.Style(self._root)
        style.theme_use("default")

        style.configure("TNotebook",        background=BG_BASE,     borderwidth=0)
        style.configure("TNotebook.Tab",    background=BG_ELEVATED, foreground=TEXT_MUTED,
                        padding=[14, 6],    font=("Segoe UI", 10))
        style.map("TNotebook.Tab",
                  background=[("selected", BG_SURFACE)],
                  foreground=[("selected", ACCENT)])

        style.configure("Treeview",         background=BG_ELEVATED, foreground=TEXT,
                        fieldbackground=BG_ELEVATED, borderwidth=0, rowheight=28)
        style.configure("Treeview.Heading", background=BG_BASE, foreground=TEXT_MUTED,
                        font=("Segoe UI", 9, "bold"), borderwidth=0)
        style.map("Treeview",
                  background=[("selected", ACCENT)],
                  foreground=[("selected", BG_BASE)])

        style.configure("Vertical.TScrollbar",  background=BG_ELEVATED,
                        troughcolor=BG_BASE, arrowcolor=TEXT_MUTED)
        style.configure("TCombobox",             fieldbackground=BG_ELEVATED,
                        background=BG_ELEVATED,  foreground=TEXT,
                        selectbackground=ACCENT, selectforeground=BG_BASE)
        style.map("TCombobox",
                  fieldbackground=[("readonly", BG_ELEVATED)],
                  foreground=[("readonly", TEXT)])

    # ── UI Structure ──────────────────────────────────────────────────────

    def _build_ui(self):
        self._build_topbar()
        body = tk.Frame(self._root, bg=BG_BASE)
        body.pack(fill="both", expand=True, padx=0, pady=0)
        self._build_sidebar(body)
        self._build_main(body)
        self._build_statusbar()

    # ── Top bar ───────────────────────────────────────────────────────────

    def _build_topbar(self):
        bar = tk.Frame(self._root, bg=BG_SURFACE, height=54)
        bar.pack(fill="x")
        bar.pack_propagate(False)

        # Logo / name
        tk.Label(
            bar, text="◈ HAMSTA LOGGER", fg=ACCENT, bg=BG_SURFACE,
            font=("Consolas", 16, "bold"),
        ).pack(side="left", padx=16, pady=10)

        tk.Label(bar, text="v1.0.0", fg=TEXT_DIM, bg=BG_SURFACE,
                 font=("Segoe UI", 9)).pack(side="left", pady=10)

        # TDP stamp (live clock)
        self._clock_var = tk.StringVar()
        tk.Label(bar, textvariable=self._clock_var, fg=TEXT_MUTED, bg=BG_SURFACE,
                 font=("Consolas", 9)).pack(side="right", padx=16)

        # Author
        tk.Label(bar, text="@Hamsta-25", fg=PURPLE, bg=BG_SURFACE,
                 font=("Segoe UI", 9, "bold")).pack(side="right", padx=4)

        _separator(self._root).pack(fill="x")

    # ── Sidebar ───────────────────────────────────────────────────────────

    def _build_sidebar(self, parent: tk.Frame):
        side = tk.Frame(parent, bg=BG_SURFACE, width=220)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)

        _label(side, "  PROJECTS", fg=TEXT_MUTED, bg=BG_SURFACE,
               font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(14, 4), padx=8)

        # Project listbox
        lb_frame = tk.Frame(side, bg=BG_SURFACE)
        lb_frame.pack(fill="both", expand=True, padx=6)

        sb = ttk.Scrollbar(lb_frame, orient="vertical")
        self._project_lb = tk.Listbox(
            lb_frame, bg=BG_ELEVATED, fg=TEXT,
            selectbackground=ACCENT, selectforeground=BG_BASE,
            activestyle="none", relief="flat", bd=0,
            font=("Segoe UI", 10), cursor="hand2",
            yscrollcommand=sb.set,
        )
        sb.config(command=self._project_lb.yview)
        self._project_lb.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self._project_lb.bind("<<ListboxSelect>>", self._on_project_select)

        _separator(side).pack(fill="x", pady=6)

        # Sidebar buttons
        for txt, cmd, col in [
            ("＋  New Project",  self._new_project,    ACCENT),
            ("⟳  Refresh",      self._refresh,        TEXT_MUTED),
            ("⤓  Export MD",    self._export_current,  WARNING),
        ]:
            _btn(side, txt, cmd, bg=BG_SURFACE, fg=col,
                 active_bg=BG_ELEVATED, anchor="w",
                 font=("Segoe UI", 9)).pack(fill="x", padx=6, pady=2)

        _separator(side).pack(fill="x", pady=6)

        # Countdown
        self._countdown_var = tk.StringVar(value="—")
        tk.Label(side, text="⏱  Days left", fg=TEXT_MUTED, bg=BG_SURFACE,
                 font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=10)
        tk.Label(side, textvariable=self._countdown_var, fg=WARNING, bg=BG_SURFACE,
                 font=("Consolas", 28, "bold")).pack(anchor="w", padx=16)

    # ── Main area ─────────────────────────────────────────────────────────

    def _build_main(self, parent: tk.Frame):
        main = tk.Frame(parent, bg=BG_BASE)
        main.pack(side="left", fill="both", expand=True)

        # Notebook
        self._nb = ttk.Notebook(main)
        self._nb.pack(fill="both", expand=True, padx=0, pady=0)

        self._tab_dash   = tk.Frame(self._nb, bg=BG_BASE)
        self._tab_phases = tk.Frame(self._nb, bg=BG_BASE)
        self._tab_log    = tk.Frame(self._nb, bg=BG_BASE)
        self._tab_risks  = tk.Frame(self._nb, bg=BG_BASE)

        self._nb.add(self._tab_dash,   text="  📊 Dashboard  ")
        self._nb.add(self._tab_phases, text="  📋 Phases  ")
        self._nb.add(self._tab_log,    text="  📓 Journal  ")
        self._nb.add(self._tab_risks,  text="  ⚠  Risks  ")

        self._build_dashboard()
        self._build_phases_tab()
        self._build_log_tab()
        self._build_risks_tab()

    # ── Dashboard ─────────────────────────────────────────────────────────

    def _build_dashboard(self):
        f = tk.Frame(self._tab_dash, bg=BG_BASE)
        f.pack(fill="both", expand=True, padx=16, pady=12)

        # Project title row
        hdr = tk.Frame(f, bg=BG_BASE)
        hdr.pack(fill="x")
        self._dash_name = tk.Label(hdr, text="—", fg=TEXT, bg=BG_BASE,
                                   font=("Segoe UI", 20, "bold"))
        self._dash_name.pack(side="left")

        self._dash_baseline = tk.Label(hdr, text="", fg=TEXT_MUTED, bg=BG_BASE,
                                       font=("Segoe UI", 9))
        self._dash_baseline.pack(side="left", padx=16, pady=6)

        _separator(f).pack(fill="x", pady=8)

        # Overall progress
        prow = tk.Frame(f, bg=BG_BASE)
        prow.pack(fill="x", pady=4)
        _label(prow, "Overall Progress", fg=TEXT_MUTED, bg=BG_BASE,
               font=("Segoe UI", 9, "bold")).pack(side="left")
        self._dash_prog_frame = tk.Frame(prow, bg=BG_BASE)
        self._dash_prog_frame.pack(side="left", padx=16)

        # Phase snapshot table
        _label(f, "Phase Snapshot", fg=ACCENT, bg=BG_BASE,
               font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(12, 4))

        cols = ("Phase", "Status", "Progress", "Priority", "Target")
        self._dash_tree = ttk.Treeview(f, columns=cols, show="headings",
                                       height=9, selectmode="none")
        widths = (220, 100, 160, 80, 150)
        for col, w in zip(cols, widths):
            self._dash_tree.heading(col, text=col)
            self._dash_tree.column(col, width=w, anchor="center" if col != "Phase" else "w")
        self._dash_tree.pack(fill="x")

        # Blockers
        self._blocker_frame = tk.Frame(f, bg=BG_BASE)
        self._blocker_frame.pack(fill="x", pady=(12, 0))

    def _refresh_dashboard(self):
        if not self._project:
            return
        p = self._project
        self._dash_name.config(text=p.name)
        self._dash_baseline.config(
            text=f"Baseline: {p.baseline_date}  |  Deadline: {p.deadline}"
        )

        # Overall progress bar
        for w in self._dash_prog_frame.winfo_children():
            w.destroy()
        pb = _progress_canvas(self._dash_prog_frame, p.overall_progress, width=280, height=18)
        pb.pack()

        # Countdown
        days = p.days_until_deadline()
        self._countdown_var.set(str(days) if days is not None else "—")

        # Phase table
        for row in self._dash_tree.get_children():
            self._dash_tree.delete(row)
        for ph in p.phases:
            col = STATUS_COL.get(ph.status, TEXT_MUTED)
            self._dash_tree.insert(
                "", "end",
                values=(ph.name, f"{ph.status_icon()} {ph.status}",
                        f"{ph.progress}%", f"{ph.priority_icon()} {ph.priority}",
                        ph.target_window),
                tags=(ph.status,),
            )
            self._dash_tree.tag_configure(ph.status, foreground=col)

        # Blockers
        for w in self._blocker_frame.winfo_children():
            w.destroy()
        if p.blockers:
            _label(self._blocker_frame, "🚨  Active Blockers",
                   fg=DANGER, bg=BG_BASE,
                   font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(4, 2))
            for b in p.blockers:
                _label(self._blocker_frame, f"  ▸ {b}", fg=WARNING, bg=BG_BASE,
                       font=("Segoe UI", 10)).pack(anchor="w")

    # ── Phases tab ────────────────────────────────────────────────────────

    def _build_phases_tab(self):
        tb = self._tab_phases

        # Toolbar
        bar = tk.Frame(tb, bg=BG_BASE)
        bar.pack(fill="x", padx=12, pady=8)
        _btn(bar, "＋ Add Phase", self._add_phase,
             bg=ACCENT, fg=BG_BASE, active_bg=ACCENT).pack(side="left", padx=4)
        _btn(bar, "✎ Edit Phase", self._edit_phase).pack(side="left", padx=4)
        _btn(bar, "✕ Delete", self._delete_phase, bg=BG_ELEVATED,
             active_bg=DANGER).pack(side="left", padx=4)
        _btn(bar, "＋ Add Task", self._add_task).pack(side="left", padx=20)
        _btn(bar, "✓ Toggle Task", self._toggle_task, bg=BG_ELEVATED,
             active_bg=SUCCESS).pack(side="left", padx=4)

        # Phase treeview
        cols = ("Phase", "Status", "Progress", "Priority", "Target Window",
                "Tasks", "Done")
        self._phase_tree = ttk.Treeview(tb, columns=cols, show="headings", height=14)
        widths = (200, 110, 160, 90, 160, 60, 50)
        for col, w in zip(cols, widths):
            self._phase_tree.heading(col, text=col)
            self._phase_tree.column(col, width=w,
                                    anchor="w" if col in ("Phase", "Target Window") else "center")

        sb = ttk.Scrollbar(tb, orient="vertical", command=self._phase_tree.yview)
        self._phase_tree.config(yscrollcommand=sb.set)
        self._phase_tree.pack(side="left", fill="both", expand=True, padx=(12, 0))
        sb.pack(side="right", fill="y", padx=(0, 8))
        self._phase_tree.bind("<Double-1>", lambda _e: self._edit_phase())

    def _refresh_phases(self):
        for row in self._phase_tree.get_children():
            self._phase_tree.delete(row)
        if not self._project:
            return
        for ph in self._project.phases:
            done_count = sum(1 for t in ph.tasks if t.done)
            col = STATUS_COL.get(ph.status, TEXT_MUTED)
            self._phase_tree.insert(
                "", "end", iid=ph.id,
                values=(ph.name,
                        f"{ph.status_icon()} {ph.status}",
                        f"{ph.progress}%",
                        f"{ph.priority_icon()} {ph.priority}",
                        ph.target_window,
                        len(ph.tasks),
                        done_count),
                tags=(ph.status,),
            )
            self._phase_tree.tag_configure(ph.status, foreground=col)

    # ── Log / Journal tab ─────────────────────────────────────────────────

    def _build_log_tab(self):
        tb = self._tab_log

        # Toolbar
        bar = tk.Frame(tb, bg=BG_BASE)
        bar.pack(fill="x", padx=12, pady=8)
        _btn(bar, "＋ New Entry", self._add_log,
             bg=ACCENT, fg=BG_BASE, active_bg=ACCENT).pack(side="left", padx=4)
        _btn(bar, "✕ Delete Entry", self._delete_log,
             active_bg=DANGER).pack(side="left", padx=4)

        # Paned: list + detail
        paned = tk.PanedWindow(tb, orient="horizontal",
                               bg=BORDER, sashwidth=4, sashrelief="flat")
        paned.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        # Entry list
        list_f = tk.Frame(paned, bg=BG_BASE)
        cols = ("Date", "Title", "Category")
        self._log_tree = ttk.Treeview(list_f, columns=cols, show="headings",
                                      height=18, selectmode="browse")
        for col, w in zip(cols, (90, 200, 90)):
            self._log_tree.heading(col, text=col)
            self._log_tree.column(col, width=w,
                                  anchor="w" if col == "Title" else "center")
        sb2 = ttk.Scrollbar(list_f, orient="vertical", command=self._log_tree.yview)
        self._log_tree.config(yscrollcommand=sb2.set)
        self._log_tree.pack(side="left", fill="both", expand=True)
        sb2.pack(side="right", fill="y")
        self._log_tree.bind("<<TreeviewSelect>>", self._on_log_select)
        paned.add(list_f, width=400)

        # Detail pane
        detail_f = tk.Frame(paned, bg=BG_SURFACE, padx=14, pady=12)
        self._log_detail_title = tk.Label(detail_f, text="", fg=ACCENT, bg=BG_SURFACE,
                                          font=("Segoe UI", 13, "bold"), wraplength=380,
                                          justify="left")
        self._log_detail_title.pack(anchor="w")
        self._log_detail_meta  = tk.Label(detail_f, text="", fg=TEXT_MUTED, bg=BG_SURFACE,
                                          font=("Consolas", 9), justify="left")
        self._log_detail_meta.pack(anchor="w", pady=(2, 6))
        _separator(detail_f).pack(fill="x", pady=4)
        self._log_detail_text = _ScrolledText(detail_f, height=10)
        self._log_detail_text.text.config(state="disabled")
        self._log_detail_text.pack(fill="both", expand=True)
        _separator(detail_f).pack(fill="x", pady=6)
        self._log_detail_stamp = tk.Label(detail_f, text="", fg=TEXT_DIM, bg=BG_SURFACE,
                                          font=("Consolas", 8), justify="left")
        self._log_detail_stamp.pack(anchor="w")
        paned.add(detail_f)

    def _refresh_log(self):
        for row in self._log_tree.get_children():
            self._log_tree.delete(row)
        if not self._project:
            return
        for e in self._project.log_entries:
            col = CATEGORY_COL.get(e.category, ACCENT)
            self._log_tree.insert(
                "", "end", iid=e.id,
                values=(e.stamp.date_ex, e.title, e.category),
                tags=(e.category,),
            )
            self._log_tree.tag_configure(e.category, foreground=col)

    def _on_log_select(self, _event):
        sel = self._log_tree.selection()
        if not sel or not self._project:
            return
        entry_id = sel[0]
        entry = next((e for e in self._project.log_entries if e.id == entry_id), None)
        if not entry:
            return
        self._log_detail_title.config(text=entry.title)
        tags_str = "  ·  ".join(entry.tags) if entry.tags else ""
        self._log_detail_meta.config(
            text=f"{entry.stamp.date_ex}  {entry.stamp.time_ex}  |  "
                 f"{entry.category}"
                 + (f"  |  {tags_str}" if tags_str else "")
        )
        self._log_detail_text.text.config(state="normal")
        self._log_detail_text.set(entry.content)
        self._log_detail_text.text.config(state="disabled")
        self._log_detail_stamp.config(text=entry.stamp.render())

    # ── Risks tab ─────────────────────────────────────────────────────────

    def _build_risks_tab(self):
        tb = self._tab_risks

        bar = tk.Frame(tb, bg=BG_BASE)
        bar.pack(fill="x", padx=12, pady=8)
        _btn(bar, "＋ Add Risk", self._add_risk,
             bg=DANGER, fg=TEXT, active_bg=DANGER).pack(side="left", padx=4)
        _btn(bar, "✕ Delete", self._delete_risk,
             active_bg=DANGER).pack(side="left", padx=4)

        cols = ("Level", "Description", "Mitigation")
        self._risk_tree = ttk.Treeview(tb, columns=cols, show="headings", height=16)
        for col, w in zip(cols, (80, 320, 300)):
            self._risk_tree.heading(col, text=col)
            self._risk_tree.column(col, width=w, anchor="w")

        sb = ttk.Scrollbar(tb, orient="vertical", command=self._risk_tree.yview)
        self._risk_tree.config(yscrollcommand=sb.set)
        self._risk_tree.pack(side="left", fill="both", expand=True, padx=(12, 0))
        sb.pack(side="right", fill="y", padx=(0, 8))

    def _refresh_risks(self):
        for row in self._risk_tree.get_children():
            self._risk_tree.delete(row)
        if not self._project:
            return
        for r in self._project.risks:
            col = RISK_COL.get(r.level, TEXT_MUTED)
            self._risk_tree.insert(
                "", "end", iid=r.id,
                values=(r.level, r.description, r.mitigation),
                tags=(r.level,),
            )
            self._risk_tree.tag_configure(r.level, foreground=col)

    # ── Status bar ────────────────────────────────────────────────────────

    def _build_statusbar(self):
        _separator(self._root).pack(fill="x")
        bar = tk.Frame(self._root, bg=BG_SURFACE, height=26)
        bar.pack(fill="x")
        bar.pack_propagate(False)
        self._status_var = tk.StringVar(value="Ready")
        tk.Label(bar, textvariable=self._status_var, fg=TEXT_MUTED, bg=BG_SURFACE,
                 font=("Segoe UI", 9), anchor="w").pack(side="left", padx=12)
        self._proj_count_var = tk.StringVar(value="0 projects")
        tk.Label(bar, textvariable=self._proj_count_var, fg=TEXT_DIM, bg=BG_SURFACE,
                 font=("Segoe UI", 9)).pack(side="right", padx=12)

    def _set_status(self, msg: str, colour: str = TEXT_MUTED):
        self._status_var.set(f"  ▸  {msg}")

    # ── Project sidebar logic ──────────────────────────────────────────────

    @_guarded
    def _load_projects(self):
        projects = self._core.list_projects()
        self._project_lb.delete(0, "end")
        for p in projects:
            self._project_lb.insert("end", f"  {p.name}")
        self._projects = projects
        self._proj_count_var.set(f"{len(projects)} project(s)")
        if projects:
            self._project_lb.selection_set(0)
            self._set_active_project(projects[0])

    def _on_project_select(self, _event):
        sel = self._project_lb.curselection()
        if not sel:
            return
        idx = sel[0]
        if idx < len(self._projects):
            self._set_active_project(self._projects[idx])

    def _set_active_project(self, project: Project):
        self._project = project
        self._refresh_all()
        self._set_status(f"Loaded: {project.name}")

    def _refresh_all(self):
        self._refresh_dashboard()
        self._refresh_phases()
        self._refresh_log()
        self._refresh_risks()

    @_guarded
    def _refresh(self):
        self._load_projects()
        self._set_status("Refreshed")

    # ── Project actions ───────────────────────────────────────────────────

    @_guarded
    def _new_project(self):
        dlg = NewProjectDialog(self._root)
        self._root.wait_window(dlg)
        if dlg.result:
            p = self._core.create_project(
                dlg.result["name"],
                dlg.result["description"],
                dlg.result["deadline"],
            )
            self._set_status(f"Created: {p.name}", SUCCESS)
            self._load_projects()
            # Select the new project
            for i, proj in enumerate(self._projects):
                if proj.id == p.id:
                    self._project_lb.selection_clear(0, "end")
                    self._project_lb.selection_set(i)
                    self._set_active_project(proj)
                    break

    @_guarded
    def _export_current(self):
        if not self._project:
            messagebox.showinfo("Export", "No project selected.")
            return
        from tkinter.filedialog import asksaveasfilename
        path = asksaveasfilename(
            parent=self._root,
            defaultextension=".md",
            filetypes=[("Markdown", "*.md"), ("All files", "*.*")],
            initialfile=f"status_tracker_{self._project.name.replace(' ', '_')}.md",
        )
        if path:
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(self._core.export_markdown(self._project))
            self._set_status(f"Exported → {path}", SUCCESS)

    # ── Phase actions ─────────────────────────────────────────────────────

    @_guarded
    def _add_phase(self):
        if not self._project:
            return
        dlg = AddPhaseDialog(self._root)
        self._root.wait_window(dlg)
        if dlg.result:
            self._core.add_phase(
                self._project,
                dlg.result["name"],
                dlg.result["priority"],
                dlg.result["window"],
            )
            self._project = self._core.get_project(self._project.id)
            self._refresh_all()
            self._set_status(f"Phase added: {dlg.result['name']}", SUCCESS)

    @_guarded
    def _edit_phase(self):
        if not self._project:
            return
        sel = self._phase_tree.selection()
        if not sel:
            messagebox.showinfo("Edit Phase", "Select a phase first.")
            return
        phase_id = sel[0]
        phase = next((ph for ph in self._project.phases if ph.id == phase_id), None)
        if not phase:
            return
        dlg = EditPhaseDialog(self._root, phase)
        self._root.wait_window(dlg)
        if dlg.result:
            self._core.update_phase(self._project, phase_id, **dlg.result)
            self._project = self._core.get_project(self._project.id)
            self._refresh_all()
            self._set_status(f"Phase updated: {phase.name}", SUCCESS)

    @_guarded
    def _delete_phase(self):
        if not self._project:
            return
        sel = self._phase_tree.selection()
        if not sel:
            return
        phase_id = sel[0]
        phase = next((ph for ph in self._project.phases if ph.id == phase_id), None)
        if not phase:
            return
        if messagebox.askyesno("Delete Phase", f"Delete phase '{phase.name}'?",
                               parent=self._root):
            self._core.delete_phase(self._project, phase_id)
            self._project = self._core.get_project(self._project.id)
            self._refresh_all()
            self._set_status(f"Phase deleted: {phase.name}")

    # ── Task actions ──────────────────────────────────────────────────────

    @_guarded
    def _add_task(self):
        if not self._project:
            return
        sel = self._phase_tree.selection()
        if not sel:
            messagebox.showinfo("Add Task", "Select a phase first.")
            return
        phase_id = sel[0]
        title = simpledialog.askstring("Add Task", "Task title:", parent=self._root)
        if title and title.strip():
            self._core.add_task(self._project, phase_id, title.strip())
            self._project = self._core.get_project(self._project.id)
            self._refresh_phases()
            self._set_status(f"Task added: {title.strip()}", SUCCESS)

    @_guarded
    def _toggle_task(self):
        if not self._project:
            return
        sel = self._phase_tree.selection()
        if not sel:
            messagebox.showinfo("Toggle Task", "Select a phase first.")
            return
        phase_id = sel[0]
        phase = next((ph for ph in self._project.phases if ph.id == phase_id), None)
        if not phase or not phase.tasks:
            messagebox.showinfo("Toggle Task", "This phase has no tasks.")
            return
        task_titles = [f"{'✓' if t.done else '○'} {t.title}" for t in phase.tasks]
        # Simple selection dialog
        dlg = tk.Toplevel(self._root)
        dlg.title("Toggle Task")
        dlg.configure(bg=BG_SURFACE)
        dlg.geometry("360x300")
        dlg.transient(self._root)
        dlg.grab_set()
        _label(dlg, f"Tasks in: {phase.name}", fg=TEXT, bg=BG_SURFACE,
               font=("Segoe UI", 10, "bold")).pack(pady=(14, 4), padx=12, anchor="w")
        lb = tk.Listbox(dlg, bg=BG_ELEVATED, fg=TEXT,
                        selectbackground=ACCENT, selectforeground=BG_BASE,
                        activestyle="none", relief="flat", bd=0,
                        font=("Consolas", 10))
        for t in task_titles:
            lb.insert("end", t)
        lb.pack(fill="both", expand=True, padx=12, pady=4)

        def _do():
            idx = lb.curselection()
            if idx:
                task_id = phase.tasks[idx[0]].id
                self._core.toggle_task(self._project, phase_id, task_id)
                self._project = self._core.get_project(self._project.id)
                self._refresh_phases()
                self._set_status("Task toggled", SUCCESS)
            dlg.destroy()

        _btn(dlg, "Toggle", _do, bg=ACCENT, fg=BG_BASE,
             active_bg=ACCENT).pack(pady=8)
        self._root.wait_window(dlg)

    # ── Log actions ───────────────────────────────────────────────────────

    @_guarded
    def _add_log(self):
        if not self._project:
            messagebox.showinfo("Log", "Select or create a project first.")
            return
        default_place = self._config.get("default_place", "HomeToRoom")
        dlg = AddLogDialog(self._root, default_place)
        self._root.wait_window(dlg)
        if dlg.result:
            self._core.add_log_entry(
                self._project,
                dlg.result["title"],
                dlg.result["content"],
                dlg.result["category"],
                dlg.result["tags"],
                dlg.result["place"],
            )
            self._project = self._core.get_project(self._project.id)
            self._refresh_log()
            self._refresh_dashboard()
            self._set_status(f"Entry logged: {dlg.result['title']}", SUCCESS)

    @_guarded
    def _delete_log(self):
        if not self._project:
            return
        sel = self._log_tree.selection()
        if not sel:
            return
        entry_id = sel[0]
        entry = next((e for e in self._project.log_entries if e.id == entry_id), None)
        if entry and messagebox.askyesno("Delete Entry",
                                         f"Delete log entry '{entry.title}'?",
                                         parent=self._root):
            self._core.delete_log_entry(self._project, entry_id)
            self._project = self._core.get_project(self._project.id)
            self._refresh_log()
            self._log_detail_title.config(text="")
            self._log_detail_meta.config(text="")
            self._log_detail_text.text.config(state="normal")
            self._log_detail_text.clear()
            self._log_detail_text.text.config(state="disabled")
            self._log_detail_stamp.config(text="")
            self._set_status("Entry deleted")

    # ── Risk actions ──────────────────────────────────────────────────────

    @_guarded
    def _add_risk(self):
        if not self._project:
            return
        dlg = AddRiskDialog(self._root)
        self._root.wait_window(dlg)
        if dlg.result:
            self._core.add_risk(
                self._project,
                dlg.result["level"],
                dlg.result["description"],
                dlg.result["mitigation"],
            )
            self._project = self._core.get_project(self._project.id)
            self._refresh_risks()
            self._refresh_dashboard()
            self._set_status(f"Risk added: [{dlg.result['level']}]", WARNING)

    @_guarded
    def _delete_risk(self):
        if not self._project:
            return
        sel = self._risk_tree.selection()
        if not sel:
            return
        risk_id = sel[0]
        risk = next((r for r in self._project.risks if r.id == risk_id), None)
        if risk and messagebox.askyesno("Delete Risk",
                                        f"Delete risk: '{risk.description[:60]}'?",
                                        parent=self._root):
            self._core.delete_risk(self._project, risk_id)
            self._project = self._core.get_project(self._project.id)
            self._refresh_risks()
            self._set_status("Risk deleted")

    # ── Clock ─────────────────────────────────────────────────────────────

    def _start_clock(self):
        self._tick()

    def _tick(self):
        now = datetime.now()
        self._clock_var.set(
            f"  {now.strftime('%H:%M:%S')}  |  {now.strftime('%d/%m/%Y')}"
        )
        self._root.after(1000, self._tick)

    # ── Close ─────────────────────────────────────────────────────────────

    def _on_close(self):
        w = self._root.winfo_width()
        h = self._root.winfo_height()
        self._config.set("window_width",  w)
        self._config.set("window_height", h)
        self._root.destroy()


# ── Launch ───────────────────────────────────────────────────────────────────

def launch():
    root = tk.Tk()
    # Withdraw during setup to suppress the blank-window flash.
    # Explicit deiconify() afterwards overrides any SW_HIDE state that Windows
    # may have injected via STARTUPINFO when the process was launched with
    # Start-Process -WindowStyle Hidden/Minimized (PS launcher compatibility).
    root.withdraw()
    app = HamstaLoggerApp(root)  # noqa: F841  (kept alive via mainloop)
    root.update_idletasks()
    root.deiconify()
    root.lift()
    root.focus_force()
    root.mainloop()


if __name__ == "__main__":
    launch()
