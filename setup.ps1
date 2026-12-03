# One-time setup: creates .venv and installs the server plus the shared converter.
# Expects the mark-it-down project next to this folder (..\mark-it-down).
# Usage:  powershell -ExecutionPolicy Bypass -File .\setup.ps1
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$base = Join-Path (Split-Path $PSScriptRoot -Parent) "mark-it-down"
if (-not (Test-Path (Join-Path $base "converter.py"))) {
    throw "Cannot find $base\converter.py. Clone/copy the mark-it-down project next to this folder."
}

python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -e $base -e ".[test]"

$py = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
Write-Host ""
Write-Host "Done. Register with Claude Code:"
Write-Host "  claude mcp add mark-it-down --scope user -- `"$py`" -m mark_it_down_mcp"
Write-Host "Claude Desktop: see README.md (config snippet uses this python path)."
