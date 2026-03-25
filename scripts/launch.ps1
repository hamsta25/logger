<#
.SYNOPSIS
    Hamsta Logger — Windows launcher (auto-triggered by VS Code on folder open).

.DESCRIPTION
    Checks Python availability, installs dependencies on first run,
    then launches the Hamsta Logger GUI in the background.

.PARAMETER Install
    Run dependency installation only and exit.

.PARAMETER CLI
    Launch the CLI interface instead of the GUI. Pass remaining args to CLI.

@author [Hamsta-25]
TDPs
{
    time_ex 13:22:45
    date_ex 20/03/2026
    place_ex HomeToRoom
}
#>

param(
    [switch]$Install,
    [switch]$CLI,
    [Parameter(ValueFromRemainingArguments)]
    [string[]]$CLIArgs
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

# ── PowerShell version guard ────────────────────────────────────────────────
if ($PSVersionTable.PSVersion.Major -lt 5) {
    Write-Host "  [FATAL] PowerShell 5.0 or higher is required." -ForegroundColor Red
    Write-Host "          Current: $($PSVersionTable.PSVersion)" -ForegroundColor Yellow
    exit 1
}

$Root     = Split-Path -Parent $PSScriptRoot
$ReqFile  = Join-Path $Root "requirements.txt"
$GuiMain  = Join-Path $Root "src\logger\gui.py"
$CLIMain  = Join-Path $Root "src\logger\cli.py"
$FlagFile = Join-Path $Root ".logger_ready"

# ── Banner ─────────────────────────────────────────────────────────────────

function Write-Banner {
    $lines = @(
        "",
        "  +------------------------------------------+",
        "  |        HAMSTA LOGGER  v1.0.0             |",
        "  |   Real-time Project Status Tracker       |",
        "  |                                          |",
        "  |   @author [Hamsta-25]                    |",
        "  +------------------------------------------+",
        ""
    )
    foreach ($line in $lines) { Write-Host $line -ForegroundColor Cyan }
}

# ── Python detection ────────────────────────────────────────────────────────

function Get-PythonExe {
    foreach ($candidate in @("python", "python3", "py")) {
        $found = Get-Command $candidate -ErrorAction SilentlyContinue
        if ($found) {
            $ver = & $found.Source --version 2>&1
            if ($ver -match "Python 3\.(1[0-9]|[89])") {
                return $found.Source
            }
        }
    }
    Write-Host "  [FATAL] Python 3.8+ not found." -ForegroundColor Red
    Write-Host "          Download from https://www.python.org/downloads/" -ForegroundColor Yellow
    exit 1
}

# ── Dependency installation ─────────────────────────────────────────────────

function Install-Deps {
    param([string]$Py)
    Write-Host "  [INFO]  Installing Python dependencies..." -ForegroundColor Yellow
    & $Py -m pip install --upgrade pip --quiet
    & $Py -m pip install -r $ReqFile --quiet
    if ($LASTEXITCODE -ne 0) {
        Write-Host "  [ERROR] pip install failed. Check requirements.txt." -ForegroundColor Red
        exit 1
    }
    Write-Host "  [OK]    Dependencies ready." -ForegroundColor Green
    New-Item -Path $FlagFile -ItemType File -Force | Out-Null
}

# ── Main ────────────────────────────────────────────────────────────────────

Write-Banner
$python = Get-PythonExe
Write-Host "  [OK]    Python: $python" -ForegroundColor Green

if ($Install) {
    Install-Deps -Py $python
    exit 0
}

if (-not (Test-Path $FlagFile)) {
    Install-Deps -Py $python
}

if ($CLI) {
    Write-Host "  [INFO]  Launching CLI..." -ForegroundColor Cyan
    & $python $CLIMain @CLIArgs
} else {
    Write-Host "  [INFO]  Launching GUI..." -ForegroundColor Cyan
    # pythonw.exe suppresses the console window cleanly; python.exe is used as
    # fallback but -WindowStyle is intentionally NOT Hidden — hiding the process
    # window state causes Tkinter (which inherits SW_HIDE from STARTUPINFO) to
    # create its root window in a hidden state that is never restored.
    $pywCmd = Get-Command pythonw -ErrorAction SilentlyContinue
    $pyw = if ($pywCmd) { $pywCmd.Source } else { $null }
    $exe = if ($pyw) { $pyw } else { $python }
    # pythonw has no console so no extra flags needed;
    # python.exe fallback: SW_HIDE only hides the console wrapper, Tk creates its own HWND
    if ($pyw) {
        Start-Process -FilePath $exe -ArgumentList "`"$GuiMain`""
    } else {
        Start-Process -FilePath $exe -ArgumentList "`"$GuiMain`"" -WindowStyle Minimized
    }
    Write-Host "  [DONE]  Hamsta Logger is running." -ForegroundColor Green
}
