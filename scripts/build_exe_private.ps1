param(
    [string]$Version = "3.0"
)

$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

$distDir = Join-Path $root "dist_exe"
$runtimeDir = Join-Path $distDir "runtime"
$stagingDir = Join-Path $root "build_private"
$embedZip = Join-Path $root "downloads\\python-3.10.11-embed-amd64.zip"
$launcherSrc = Join-Path $root "launcher\\AgentPortfolioTrackerLauncher.cs"
$launcherExe = Join-Path $distDir "AgentPortfolioTracker.exe"
$csc = "C:\\Windows\\Microsoft.NET\\Framework64\\v4.0.30319\\csc.exe"

if (-not (Test-Path $embedZip)) {
    throw "Embedded Python zip not found: $embedZip"
}
if (-not (Test-Path $csc)) {
    throw "C# compiler not found: $csc"
}

if (Test-Path $distDir) { Remove-Item $distDir -Recurse -Force }
if (Test-Path $stagingDir) { Remove-Item $stagingDir -Recurse -Force }

New-Item -ItemType Directory -Force -Path $distDir | Out-Null
New-Item -ItemType Directory -Force -Path $runtimeDir | Out-Null
New-Item -ItemType Directory -Force -Path $stagingDir | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $distDir "assets") | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $distDir "agent_portfolio_tracker") | Out-Null

Expand-Archive -Path $embedZip -DestinationPath $runtimeDir -Force
New-Item -ItemType Directory -Force -Path (Join-Path $runtimeDir "Lib\\site-packages") | Out-Null

Copy-Item "assets\\app_icon.ico" (Join-Path $distDir "assets\\app_icon.ico") -Force
Copy-Item "assets\\app_icon.png" (Join-Path $distDir "assets\\app_icon.png") -Force
Copy-Item ".venv\\Lib\\site-packages\\*" (Join-Path $runtimeDir "Lib\\site-packages") -Recurse -Force

$pthPath = Join-Path $runtimeDir "python310._pth"
$pthContent = @"
python310.zip
.
..
Lib\site-packages

import site
"@
[System.IO.File]::WriteAllText($pthPath, $pthContent, [System.Text.Encoding]::ASCII)

Copy-Item "app.py" (Join-Path $stagingDir "app.py") -Force
Copy-Item "agent_portfolio_tracker\\*" (Join-Path $stagingDir "agent_portfolio_tracker") -Recurse -Force

& (Join-Path $runtimeDir "python.exe") -m compileall -b $stagingDir | Out-Null

Copy-Item (Join-Path $stagingDir "app.pyc") (Join-Path $distDir "app.pyc") -Force
Copy-Item (Join-Path $stagingDir "agent_portfolio_tracker\\*.pyc") (Join-Path $distDir "agent_portfolio_tracker") -Recurse -Force

& $csc /nologo /target:winexe /out:$launcherExe /win32icon:assets\\app_icon.ico $launcherSrc

Write-Host "Private EXE build completed in dist_exe\\AgentPortfolioTracker.exe"
