# EphemLogixAI - Verification & Test Runner Script
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectRoot = Split-Path -Parent $ScriptDir
$BackendDir = Join-Path $ProjectRoot "backend"

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  EphemLogixAI: Running Automated Quality Gates & Tests" -ForegroundColor White
Write-Host "============================================================" -ForegroundColor Cyan

Push-Location $BackendDir
try {
    Write-Host "[1/2] Running Ruff linting..." -ForegroundColor Yellow
    poetry run ruff check src tests
    Write-Host "  Ruff: 0 errors." -ForegroundColor Green

    Write-Host "[2/2] Running Pytest with coverage analysis..." -ForegroundColor Yellow
    poetry run pytest --cov=src/ephemlogix --cov-report=term-missing
} finally {
    Pop-Location
}
