# Installation Guide

## Windows (recommended)

### Prerequisites

- **Python 3.8+** — [https://www.python.org/downloads/](https://www.python.org/downloads/)
  - During install, check **"Add Python to PATH"**
- **VS Code** — [https://code.visualstudio.com/](https://code.visualstudio.com/)
- **Git** — [https://git-scm.com/](https://git-scm.com/)

### Steps

```powershell
# 1. Clone
git clone https://github.com/hamsta25/logger.git
cd logger

# 2. Run the installer (creates deps + desktop shortcut)
powershell -ExecutionPolicy Bypass -File scripts\install.ps1

# 3. Open in VS Code — GUI auto-launches
code .
```

VS Code will ask **"Allow automatic tasks?"** on first open — click **Allow**.
After that the Logger GUI starts silently every time you open this workspace.

### Manual launch (no VS Code)

```powershell
# after running install.ps1 --- entry points active everywhere:
hamsta-logger-gui

# without install, from the repo root:
python src\logger\gui.py

# or using the module system:
cd src
python -m logger.gui
```

---

## macOS / Linux

```bash
# 1. Clone
git clone https://github.com/hamsta25/logger.git
cd logger

# 2. Install pytest (only dep for tests)
pip3 install -r requirements.txt

# 3. Launch GUI
python3 src/logger/gui.py
```

For VS Code auto-launch on macOS/Linux, the `osx`/`linux` entries in
`.vscode/tasks.json` use `python3 src/logger/gui.py` directly.

---

## Troubleshooting

| Symptom | Fix |
|---------|-----|
| `python` not found | Re-run Python installer and check "Add to PATH" |
| tkinter missing (Linux) | `sudo apt install python3-tk` |
| VS Code doesn't auto-launch | Open Command Palette → *Tasks: Manage Automatic Tasks* → Allow |
| Permission denied (PS1) | Run PowerShell as Administrator once, or use `Set-ExecutionPolicy RemoteSigned -Scope CurrentUser` |
| PS1 parser error (unexpected token / missing `}`) | File was saved with wrong encoding. Re-save `launch.ps1` / `install.ps1` as **UTF-8 without BOM** in VS Code (bottom-right encoding selector). The scripts must be plain ASCII-safe. |
| GUI launched but **window is not visible** | The process was started with a hidden-window flag (e.g. via older `launch.ps1`). Run the installer again (`scripts\install.ps1`) to pick up the fixed launcher, then re-open VS Code. You can also launch manually: `python src\logger\gui.py` |
| GUI window appears then immediately disappears | Python exception at startup — launch from a terminal to see the traceback: `python src\logger\gui.py` |
| `pythonw` not found warning | Normal — `pythonw.exe` is optional. The launcher falls back to `python.exe` automatically. |
| PowerShell version error | Requires PowerShell 5.0+. Check with `$PSVersionTable.PSVersion`. Update via Windows Update or install PowerShell 7. |

---

@author [Hamsta-25]
TDPs
{
    time_ex  13:22:45
    date_ex  20/03/2026
    place_ex HomeToRoom
}
