# Hamsta Logger

> Real-time Project Status Tracker — Logger, Journal & Dashboard

A zero-dependency, self-contained Python tool that tracks **phases, tasks, risks, deadlines
and journal entries** for any project. Launches automatically in VS Code on Windows via a
single PowerShell hook.

---

## Quick Start (Windows + VS Code)

```bash
# 1  Clone the repo
git clone https://github.com/hamsta25/logger.git
cd logger

# 2  Install (one-time)
powershell -ExecutionPolicy Bypass -File scripts\install.ps1

# 3  Open in VS Code — the GUI starts automatically
code .
```

**Or run manually:**
```bash
# After running install.ps1 (entry points active):
hamsta-logger-gui             # GUI
hamsta-logger --help          # CLI

# Without install — from the repo root:
python src/logger/gui.py      # GUI  (script guard handles the import context)

# Explicit module invocation (also works after cd src):
# cd src && python -m logger.gui
```

---

## Features

| Feature | Description |
|---------|-------------|
| 📊 Dashboard | Executive snapshot: overall progress, phase table, countdown, blockers |
| 📋 Phases | Add / edit / delete phases with status, progress, priority and target window |
| ✅ Tasks | Per-phase task list with toggle-done |
| 📓 Journal | Timestamped log entries with category, tags and TDP stamp |
| ⚠ Risks | Risk register (HIGH / MEDIUM / LOW) with mitigation notes |
| ⤓ Export | One-click Markdown export (`status_tracker.md`) |
| ⏱ Countdown | Live days-until-deadline counter |
| 🔒 Local only | All data stored in `~/.hamsta_logger/data/` — nothing leaves your machine |

---

## CLI Reference

```
hamsta-logger list
hamsta-logger new "CWMUN Singapore 2026" --deadline 22/04/2026
hamsta-logger phase-add <id> "Application Recovery" --priority Critical
hamsta-logger risk-add  <id> HIGH "LMS access blocked" --mitigation "Email support"
hamsta-logger log        <id> "Session 3" "Attended Generative AI talk" --place Singapore
hamsta-logger export     <id> --out status_tracker.md
hamsta-logger show       <id>
```

---

## Data & Privacy

- All data is stored locally in `%USERPROFILE%\.hamsta_logger\data\` (Windows) or
  `~/.hamsta_logger/data/` (macOS / Linux).
- **Nothing is sent to any server, cloud service, or third party.**
- Files are plain JSON. Optional AES-256 encryption is available via `pip install cryptography`.

---

## Directory Layout

```
logger/
├── src/logger/
│   ├── __init__.py    # Package entry-point
│   ├── models.py      # Data models (Project, Phase, Task, Risk, LogEntry, TDPStamp)
│   ├── config.py      # Configuration (~/.hamsta_logger/config.json)
│   ├── store.py       # JSON persistence layer
│   ├── core.py        # Business logic
│   ├── cli.py         # Command-line interface
│   └── gui.py         # Tkinter GUI
├── scripts/
│   ├── launch.ps1     # VS Code auto-launch (Windows)
│   └── install.ps1    # Windows installer & desktop shortcut
├── .vscode/
│   ├── tasks.json     # Auto-launch on folder open
│   └── settings.json
├── tests/             # pytest test suite
├── docs/
├── requirements.txt
└── pyproject.toml
```

---

## TDP Stamp

Every log entry is stamped:

```
@author [Hamsta-25]
TDPs
{
    time_ex  13:22:45
    date_ex  20/03/2026
    place_ex HomeToRoom
}
```

Change the default place in the config or pass `--place` via CLI.

---

## Running Tests

```bash
pip install pytest
pytest tests/ -v
```

---

## Roadmap

- [ ] macOS / Linux `.sh` launcher
- [ ] Encrypted data-at-rest (AES-256 via `cryptography`)
- [ ] Export to PDF / HTML
- [ ] Multi-user / team sync (optional remote backend)

---

@author [Hamsta-25]
TDPs
{
    15:04:45
    20/03/2026
    HomeToRoom
}
