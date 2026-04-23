param(
    [string]$Version = "3.0"
)

$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

$iscc = Get-Command iscc.exe -ErrorAction SilentlyContinue
if (-not $iscc) {
    $candidate = "C:\\Program Files (x86)\\Inno Setup 6\\ISCC.exe"
    if (Test-Path $candidate) {
        $isccPath = $candidate
    } else {
        throw "Inno Setup Compiler (iscc.exe) was not found. Install Inno Setup first."
    }
} else {
    $isccPath = $iscc.Source
}

& (Join-Path $PSScriptRoot "build_exe_private.ps1") -Version $Version
& $isccPath "/DMyAppVersion=$Version" "installer\\AgentPortfolioTracker.iss"

Write-Host "Installer build completed in dist_installer\\AgentPortfolioTrackerSetup.exe"
