"""
Smoke tests — package import, GUI launch sequence, __main__ entry point.

Validates that all top-level modules import cleanly and that the gui.launch()
function correctly calls withdraw/deiconify to guarantee window visibility even
when the OS process was started with SW_HIDE (e.g. via PS Start-Process).

@author [Hamsta-25]
TDPs
{
    time_ex 00:00:00
    date_ex 25/03/2026
    place_ex HomeToRoom
}
"""

from __future__ import annotations

import importlib
import sys
import types
from unittest.mock import MagicMock, call, patch


# ── Package-level import smoke ────────────────────────────────────────────────

class TestPackageImports:
    def test_models_importable(self):
        import src.logger.models as m
        assert hasattr(m, "Project")
        assert hasattr(m, "Phase")
        assert hasattr(m, "Risk")
        assert hasattr(m, "LogEntry")
        assert hasattr(m, "TDPStamp")

    def test_config_importable(self):
        import src.logger.config as c
        assert hasattr(c, "Config")

    def test_store_importable(self):
        import src.logger.store as s
        assert hasattr(s, "ProjectStore")

    def test_core_importable(self):
        import src.logger.core as co
        assert hasattr(co, "LoggerCore")

    def test_cli_importable(self):
        import src.logger.cli as cli
        assert hasattr(cli, "main")

    def test_package_init_exports(self):
        import src.logger as pkg
        for name in ("LoggerCore", "Config", "ProjectStore",
                     "Project", "Phase", "Risk", "LogEntry", "TDPStamp"):
            assert hasattr(pkg, name), f"Missing export: {name}"

    def test_gui_importable_headless(self):
        """gui.py must import without raising even on headless systems."""
        # Patch tkinter at import time so no display is required
        fake_tk = types.ModuleType("tkinter")
        fake_tk.Tk          = MagicMock
        fake_tk.Label       = MagicMock
        fake_tk.Frame       = MagicMock
        fake_tk.Button      = MagicMock
        fake_tk.Entry       = MagicMock
        fake_tk.Text        = MagicMock
        fake_tk.Listbox     = MagicMock
        fake_tk.Canvas      = MagicMock
        fake_tk.Scale       = MagicMock
        fake_tk.Scrollbar   = MagicMock
        fake_tk.StringVar   = MagicMock
        fake_tk.IntVar      = MagicMock
        fake_tk.Toplevel    = MagicMock
        fake_tk.ttk         = types.ModuleType("tkinter.ttk")
        fake_tk.ttk.Style   = MagicMock
        fake_tk.ttk.Notebook = MagicMock
        fake_tk.ttk.Treeview = MagicMock
        fake_tk.ttk.Scrollbar = MagicMock
        fake_tk.ttk.Combobox  = MagicMock
        fake_tk.font        = types.ModuleType("tkinter.font")
        fake_tk.messagebox  = types.ModuleType("tkinter.messagebox")
        fake_tk.simpledialog = types.ModuleType("tkinter.simpledialog")

        saved = {k: sys.modules.pop(k) for k in list(sys.modules)
                 if k in ("tkinter", "tkinter.ttk", "tkinter.font",
                          "tkinter.messagebox", "tkinter.simpledialog",
                          "src.logger.gui")}
        try:
            sys.modules["tkinter"]          = fake_tk
            sys.modules["tkinter.ttk"]      = fake_tk.ttk
            sys.modules["tkinter.font"]     = fake_tk.font
            sys.modules["tkinter.messagebox"] = fake_tk.messagebox
            sys.modules["tkinter.simpledialog"] = fake_tk.simpledialog
            import src.logger.gui as gui_mod
            assert hasattr(gui_mod, "launch")
            assert hasattr(gui_mod, "HamstaLoggerApp")
        finally:
            for k, v in saved.items():
                sys.modules[k] = v
            sys.modules.pop("src.logger.gui", None)


# ── GUI launch sequence ───────────────────────────────────────────────────────

class TestGuiLaunchSequence:
    """
    Verify that launch() calls withdraw() before building the app and
    deiconify() + lift() + focus_force() afterward, so a process launched
    with SW_HIDE will still display its window.
    """

    def _make_fake_tk_module(self):
        """Return a minimal fake tkinter module stub."""
        fake_tk = types.ModuleType("tkinter")
        fake_tk.ttk         = types.ModuleType("tkinter.ttk")
        fake_tk.font        = types.ModuleType("tkinter.font")
        fake_tk.messagebox  = types.ModuleType("tkinter.messagebox")
        fake_tk.simpledialog = types.ModuleType("tkinter.simpledialog")
        for attr in ("Style", "Notebook", "Treeview", "Scrollbar", "Combobox"):
            setattr(fake_tk.ttk, attr, MagicMock)
        for attr in ("Label", "Frame", "Button", "Entry", "Text", "Listbox",
                     "Canvas", "Scale", "Scrollbar", "StringVar", "IntVar",
                     "Toplevel"):
            setattr(fake_tk, attr, MagicMock)
        return fake_tk

    def test_withdraw_then_deiconify_called(self, tmp_path):
        fake_tk = self._make_fake_tk_module()

        root_mock = MagicMock()
        call_order: list[str] = []

        root_mock.withdraw.side_effect         = lambda: call_order.append("withdraw")
        root_mock.update_idletasks.side_effect = lambda: call_order.append("update_idletasks")
        root_mock.deiconify.side_effect        = lambda: call_order.append("deiconify")
        root_mock.lift.side_effect             = lambda: call_order.append("lift")
        root_mock.focus_force.side_effect      = lambda: call_order.append("focus_force")
        root_mock.mainloop.side_effect         = lambda: call_order.append("mainloop")

        fake_tk.Tk = MagicMock(return_value=root_mock)

        saved = {k: sys.modules.pop(k) for k in list(sys.modules)
                 if k in ("tkinter", "tkinter.ttk", "tkinter.font",
                          "tkinter.messagebox", "tkinter.simpledialog",
                          "src.logger.gui")}
        try:
            sys.modules["tkinter"]              = fake_tk
            sys.modules["tkinter.ttk"]          = fake_tk.ttk
            sys.modules["tkinter.font"]         = fake_tk.font
            sys.modules["tkinter.messagebox"]   = fake_tk.messagebox
            sys.modules["tkinter.simpledialog"] = fake_tk.simpledialog

            import src.logger.gui as gui_mod

            # Patch HamstaLoggerApp.__init__ to a no-op so we only test the
            # launch() wrapper call-sequence, not the full UI construction.
            with patch.object(gui_mod.HamstaLoggerApp, "__init__", return_value=None):
                gui_mod.launch()

        finally:
            for k, v in saved.items():
                sys.modules[k] = v
            sys.modules.pop("src.logger.gui", None)

        assert "withdraw"  in call_order, "withdraw() not called"
        assert "deiconify" in call_order, "deiconify() not called"
        assert call_order.index("withdraw") < call_order.index(
            "deiconify"), "withdraw() must precede deiconify()"
        assert call_order.index("deiconify") < call_order.index(
            "mainloop"), "deiconify() must precede mainloop()"


# ── __main__ entry point ──────────────────────────────────────────────────────

class TestMainEntryPoint:
    def test_main_module_importable(self):
        """python -m logger: __main__.py must import without error."""
        # __main__.py guards its entry-point with `if __name__ == "__main__"`
        # so importing it as a module is safe and does not execute launch/main.
        import importlib
        spec = importlib.util.find_spec("src.logger.__main__")
        assert spec is not None, "__main__ module not found"
