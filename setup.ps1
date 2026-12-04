# Rebuilds .venv from scratch: installs the server plus the shared converter.
# Expects the mark-it-down project next to this folder (..\mark-it-down).
# Usage:  powershell -ExecutionPolicy Bypass -File .\setup.ps1          (clean + rebuild)
#         powershell -ExecutionPolicy Bypass -File .\setup.ps1 -Clean   (clean only)
param([switch]$Clean)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

Write-Host "Stopping processes running from .venv..."
$venv = Join-Path $PSScriptRoot ".venv"
Get-Process | Where-Object { $_.Path -and $_.Path.StartsWith("$venv\", "OrdinalIgnoreCase") } |
    Stop-Process -Force
Start-Sleep -Milliseconds 500

Write-Host "Cleaning rebuildable files..."
if (Test-Path ".venv") { Remove-Item ".venv" -Recurse -Force }
Get-ChildItem -Recurse -Force -Directory -Include "__pycache__", ".pytest_cache", "*.egg-info" `
    -ErrorAction SilentlyContinue |
    Where-Object { $_.FullName -notmatch '\\\.git\\' } |
    Remove-Item -Recurse -Force
if ($Clean) { return }

$base = Join-Path (Split-Path $PSScriptRoot -Parent) "mark-it-down"
if (-not (Test-Path (Join-Path $base "converter.py"))) {
    throw "Cannot find $base\converter.py. Clone/copy the mark-it-down project next to this folder."
}

# Python 3.12: markitdown[all] dependencies (youtube-transcript-api etc.) don't support 3.14 yet.
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -e $base -e ".[test]"

$py = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
Write-Host ""
Write-Host "Done. Register with Claude Code:"
Write-Host "  claude mcp add mark-it-down --scope user -- `"$py`" -m mark_it_down_mcp"
Write-Host "Claude Desktop: see README.md (config snippet uses this python path)."
