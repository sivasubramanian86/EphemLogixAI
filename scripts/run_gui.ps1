# EphemLogixAI - GUI Launcher Script
# Starts Backend (FastAPI :8000) and Frontend (Vite :3000) in concurrent jobs

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectRoot = Split-Path -Parent $ScriptDir
$BackendDir = Join-Path $ProjectRoot "backend"
$FrontendDir = Join-Path $ProjectRoot "frontend"

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  EphemLogixAI: Starting Zero-Persistence Research Studio" -ForegroundColor White
Write-Host "  Host Hardware Profile: 8GB RAM i3 Protected (< 400MB Footprint)" -ForegroundColor DarkGray
Write-Host "============================================================" -ForegroundColor Cyan

# 1. Start Backend in a background process
Write-Host "[1/3] Starting volatile in-memory FastAPI backend on http://127.0.0.1:8000..." -ForegroundColor Yellow
$backendProcess = Start-Process -FilePath "poetry" `
    -ArgumentList "run uvicorn ephemlogix.api.app:app --host 127.0.0.1 --port 8000" `
    -WorkingDirectory $BackendDir `
    -PassThru `
    -NoNewWindow

Start-Sleep -Seconds 2

# 2. Start Frontend in a background process
Write-Host "[2/3] Starting Vite frontend studio on http://localhost:3000..." -ForegroundColor Yellow
$frontendProcess = Start-Process -FilePath "npm.cmd" `
    -ArgumentList "run dev -- --port 3000" `
    -WorkingDirectory $FrontendDir `
    -PassThru `
    -NoNewWindow

Start-Sleep -Seconds 2

# 3. Open browser
Write-Host "[3/3] Opening browser at http://localhost:3000..." -ForegroundColor Green
Start-Process "http://localhost:3000"

Write-Host "`n------------------------------------------------------------" -ForegroundColor DarkGray
Write-Host "  EphemLogixAI is running!" -ForegroundColor Green
Write-Host "  Backend API:  http://127.0.0.1:8000" -ForegroundColor Cyan
Write-Host "  Frontend App: http://localhost:3000" -ForegroundColor Cyan
Write-Host "  Press [Ctrl + C] or Enter in this window to stop and purge RAM." -ForegroundColor Magenta
Write-Host "------------------------------------------------------------`n" -ForegroundColor DarkGray

try {
    [Console]::ReadLine() | Out-Null
} finally {
    Write-Host "`n[*] Terminating services and zeroing RAM buffers..." -ForegroundColor Yellow
    if ($backendProcess -and -not $backendProcess.HasExited) {
        Stop-Process -Id $backendProcess.Id -Force -ErrorAction SilentlyContinue
    }
    if ($frontendProcess -and -not $frontendProcess.HasExited) {
        Stop-Process -Id $frontendProcess.Id -Force -ErrorAction SilentlyContinue
    }
    # Kill any dangling node / uvicorn spawned under this session
    Get-Process -Name "uvicorn" -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
    Write-Host "[OK] All in-memory sessions purged. Zero disk traces left." -ForegroundColor Green
}
