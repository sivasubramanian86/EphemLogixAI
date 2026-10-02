# EphemLogixAI - One-Click Environment Setup Script
param(
    [switch]$Force
)

$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectRoot = Split-Path -Parent $ScriptDir

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  EphemLogixAI: Zero-Persistence Environment Setup" -ForegroundColor White
Write-Host "============================================================" -ForegroundColor Cyan

# 1. Check Python
Write-Host "[1/4] Verifying Python runtime..." -ForegroundColor Yellow
$pyVer = python --version 2>&1
Write-Host "  Detected: $pyVer" -ForegroundColor Green

# 2. Check Node & npm
Write-Host "[2/4] Verifying Node.js & npm..." -ForegroundColor Yellow
$nodeVer = node --version 2>&1
$npmVer = npm --version 2>&1
Write-Host "  Detected: Node $nodeVer | npm $npmVer" -ForegroundColor Green

# 3. Setup Backend (Poetry)
Write-Host "[3/4] Installing backend dependencies via Poetry..." -ForegroundColor Yellow
Push-Location "$ProjectRoot\backend"
try {
    poetry install --no-interaction
    Write-Host "  Backend dependencies installed successfully." -ForegroundColor Green
} finally {
    Pop-Location
}

# 4. Setup Frontend (npm)
Write-Host "[4/4] Installing frontend dependencies via npm..." -ForegroundColor Yellow
Push-Location "$ProjectRoot\frontend"
try {
    npm install
    npm run build
    Write-Host "  Frontend compiled and bundled successfully." -ForegroundColor Green
} finally {
    Pop-Location
}

Write-Host "`n[OK] Setup complete! You can now run:" -ForegroundColor Green
Write-Host "  GUI Mode: .\scripts\run_gui.ps1" -ForegroundColor Cyan
Write-Host "  CLI Mode: .\scripts\run_cli.ps1 -Files 'samples\privacy_preserving_rag.md' -Query 'Explain the architecture'" -ForegroundColor Cyan
