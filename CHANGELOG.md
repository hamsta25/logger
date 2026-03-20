# Changelog

All notable changes to this project will be documented in this file.

## [1.0.0] — 2026-03-20

### Added
- Core data models: `TDPStamp`, `Task`, `Phase`, `Risk`, `LogEntry`, `Project`
- JSON-backed persistence layer (`ProjectStore`) with atomic writes
- Configuration management (`Config`) stored in `~/.hamsta_logger/config.json`
- `LoggerCore` — full CRUD: projects, phases, tasks, risks, log entries
- Markdown export (`export_markdown`) matching the `status_tracker.md` format
- Dark-theme Tkinter GUI with:
  - Live clock / TDP stamp in title bar
  - Project sidebar with countdown timer
  - Dashboard tab: executive snapshot, phase table, progress bars, blockers
  - Phases tab: add / edit / delete phases; add / toggle / delete tasks
  - Journal tab: chronological log entries with detail pane and TDP stamp
  - Risks tab: colour-coded risk register (HIGH / MEDIUM / LOW)
  - One-click Markdown export via file dialog
- Full CLI (`hamsta-logger`): `list`, `new`, `log`, `show`, `export`, `phase-add`, `risk-add`
- Windows PowerShell launcher (`scripts/launch.ps1`) — auto-detects Python, installs deps on first run, launches GUI
- Windows installer (`scripts/install.ps1`) — deps, data dir, desktop shortcut
- VS Code tasks: auto-launch on folder open (`runOn: folderOpen`), install, manual launch, run tests
- pytest test suite: `test_models.py`, `test_store.py`, `test_core.py`
- Documentation: `README.md`, `docs/INSTALLATION.md`, `docs/USER_GUIDE.md`, `docs/SECURITY.md`
- `pyproject.toml` with `hamsta-logger` and `hamsta-logger-gui` entry points

---

@author [Hamsta-25]
TDPs
{
    time_ex  13:22:45
    date_ex  20/03/2026
    place_ex HomeToRoom
}
