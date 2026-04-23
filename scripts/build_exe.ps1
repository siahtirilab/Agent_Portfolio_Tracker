param(
    [string]$Version = "3.0"
)

$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

$python = Join-Path $root ".venv\\Scripts\\python.exe"
if (-not (Test-Path $python)) {
    throw "Virtual environment not found at .venv. Create it first."
}

& $python -m pip install --upgrade pip cx_Freeze

$distDir = Join-Path $root "dist"
$buildDir = Join-Path $root "build"
if (Test-Path $distDir) { Remove-Item $distDir -Recurse -Force }
if (Test-Path $buildDir) { Remove-Item $buildDir -Recurse -Force }

& $python setup_freeze.py build_exe --build-exe dist

Write-Host "EXE build completed in dist\\AgentPortfolioTracker.exe"
