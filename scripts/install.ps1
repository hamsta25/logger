<#
.SYNOPSIS
    Hamsta Logger — full Windows installer.

.DESCRIPTION
    Installs Python dependencies, creates a desktop shortcut,
    and optionally registers a VS Code workspace task.

@author [Hamsta-25]
TDPs
{
    time_ex 13:22:45
    date_ex 20/03/2026
    place_ex HomeToRoom
}
#>

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$Root    = Split-Path -Parent $PSScriptRoot
$ReqFile = Join-Path $Root "requirements.txt"

Write-Host ""
Write-Host "  +------------------------------------------+" -ForegroundColor Cyan
Write-Host "  |   HAMSTA LOGGER -- Windows Installer      |" -ForegroundColor Cyan
Write-Host "  +------------------------------------------+" -ForegroundColor Cyan
Write-Host ""

# ── 1. Python ────────────────────────────────────────────────────────────────

$python = $null
foreach ($c in @("python", "python3", "py")) {
    $found = Get-Command $c -ErrorAction SilentlyContinue
    if ($found) { $python = $found.Source; break }
}
if (-not $python) {
    Write-Host "  [FATAL] Python 3.8+ is required." -ForegroundColor Red
    Write-Host "          https://www.python.org/downloads/" -ForegroundColor Yellow
    exit 1
}
Write-Host "  [OK]    Python: $python" -ForegroundColor Green

# ── 2. Dependencies ───────────────────────────────────────────────────────────

Write-Host "  [INFO]  Installing dependencies..." -ForegroundColor Yellow
& $python -m pip install --upgrade pip --quiet
& $python -m pip install -r $ReqFile --quiet
if ($LASTEXITCODE -ne 0) {
    Write-Host "  [ERROR] pip install failed." -ForegroundColor Red
    exit 1
}
# Install package in editable mode so entry-points and `python -m logger.gui`
# work from any working directory without setting PYTHONPATH.
& $python -m pip install -e . --quiet
if ($LASTEXITCODE -ne 0) {
    Write-Host "  [WARN]  Editable install failed - run from repo root or set PYTHONPATH manually." -ForegroundColor Yellow
} else {
    Write-Host "  [OK]    Package installed (hamsta-logger entry points active)." -ForegroundColor Green
}
Write-Host "  [OK]    Dependencies installed." -ForegroundColor Green
New-Item -Path (Join-Path $Root ".logger_ready") -ItemType File -Force | Out-Null

# ── 3. Data directory ─────────────────────────────────────────────────────────

$dataDir = Join-Path $env:USERPROFILE ".hamsta_logger\data"
New-Item -Path $dataDir -ItemType Directory -Force | Out-Null
Write-Host "  [OK]    Data directory: $dataDir" -ForegroundColor Green

# ── 4. Desktop shortcut ───────────────────────────────────────────────────────

$desktop  = [Environment]::GetFolderPath("Desktop")
$lnkPath  = Join-Path $desktop "Hamsta Logger.lnk"
$guiPath  = Join-Path $Root "src\logger\gui.py"
$pywCmd  = Get-Command pythonw -ErrorAction SilentlyContinue
$pyw     = if ($pywCmd) { $pywCmd.Source } else { $null }
$exePath = if ($pyw) { $pyw } else { $python }

$wsh = New-Object -ComObject WScript.Shell
$sc  = $wsh.CreateShortcut($lnkPath)
$sc.TargetPath       = $exePath
$sc.Arguments        = "-m logger.gui"
$sc.WorkingDirectory = (Join-Path $Root "src")
$sc.IconLocation     = "shell32.dll,21"
$sc.Description      = "Hamsta Logger - Project Status Tracker"
$sc.Save()
Write-Host "  [OK]    Shortcut: $lnkPath" -ForegroundColor Green

# ── 5. Done ───────────────────────────────────────────────────────────────────

Write-Host ""
Write-Host "  ==========================================" -ForegroundColor Cyan
Write-Host "  Installation complete." -ForegroundColor Green
Write-Host "  Launch options:" -ForegroundColor White
Write-Host "    - Double-click 'Hamsta Logger' on the Desktop" -ForegroundColor White
Write-Host "    - Open this repo in VS Code (auto-launch task)" -ForegroundColor White
Write-Host "    - Run: scripts\launch.ps1" -ForegroundColor White
Write-Host "    - Run: python src/logger/gui.py" -ForegroundColor White
Write-Host "  ==========================================" -ForegroundColor Cyan
Write-Host ""
