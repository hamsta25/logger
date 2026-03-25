# User Guide

## Launching the App

| Method | Command / Action |
|--------|------------------|
| VS Code auto-launch | Open the workspace folder in VS Code - GUI starts automatically |
| Entry point (after install) | `hamsta-logger-gui` |
| Direct script (repo root) | `python src\logger\gui.py` |
| Module invocation | `cd src` then `python -m logger.gui` |
| PowerShell launcher | `powershell -ExecutionPolicy Bypass -File scripts\launch.ps1` |
| Desktop shortcut | Run `scripts\install.ps1` once to create it |

> **Window not visible?** If you opened the app via the auto-launch task and can’t find the window: check the Windows taskbar, press **Win+Tab**, or run `python src\logger\gui.py` directly from a terminal to confirm it’s starting correctly.

---

## First Run

On first launch the app opens with an empty project list.
Click **＋ New Project** in the left sidebar to create your first project.

---

## Creating a Project

Fill in:
- **Project Name** (required) — e.g. `CWMUN Singapore 2026`
- **Deadline** — `DD/MM/YYYY` format, e.g. `22/04/2026`
- **Description** — optional free-text summary

The project is saved immediately to `~/.hamsta_logger/data/`.

---

## Dashboard Tab

The dashboard shows an **Executive Snapshot**:

| Element | Description |
|---------|-------------|
| Project name & baseline | Top header |
| Overall progress bar | Auto-calculated from phase averages |
| ⏱ Days left | Sidebar countdown to deadline |
| Phase Snapshot table | All phases with status, progress, priority |
| Active Blockers | Any blockers added to the project |

---

## Phases Tab

### Adding a Phase
1. Click **＋ Add Phase**
2. Enter name, priority (`Critical / High / Medium / Low`) and target window
3. Click **Add Phase**

### Editing a Phase
1. Select a phase in the table (single-click)
2. Click **✎ Edit Phase** (or double-click the row)
3. Update status, progress slider (0–100) and priority

### Tasks
- Select a phase → **＋ Add Task** → enter title
- Select a phase → **✓ Toggle Task** → choose task to mark done/undone

---

## Journal Tab

Every entry gets a **TDP Stamp**:
```
@author [Hamsta-25]
TDPs
{
    time_ex  15:00:00
    date_ex  13/03/2026
    place_ex Singapore
}
```

### Adding an Entry
1. Click **＋ New Entry**
2. Fill title, category, place, tags, and content
3. Click **Save Entry**

Entries appear newest-first. Click any row to read the full content.

---

## Risks Tab

Risks are colour-coded:
- 🔴 **HIGH** — immediate threat
- 🟡 **MEDIUM** — monitor closely
- 🟢 **LOW** — acceptable

Add a risk with level, description and mitigation steps.

---

## Exporting to Markdown

Click **⤓ Export MD** in the sidebar.
Choose a filename (default: `status_tracker_<name>.md`).
The exported file matches the `status_tracker.md` format exactly.

---

## CLI Quick Reference

```bash
python src/logger/cli.py list
python src/logger/cli.py new "My Project" --deadline 22/04/2026
python src/logger/cli.py log <id> "Session 3" "Attended AI talk" --place Singapore
python src/logger/cli.py export <id> --out status_tracker.md
```

---

@author [Hamsta-25]
TDPs
{
    time_ex  13:22:45
    date_ex  20/03/2026
    place_ex HomeToRoom
}
