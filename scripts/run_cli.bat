@echo off
REM EphemLogixAI - Windows Batch CLI Launcher
cd /d "%~dp0.."
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run_cli.ps1" %*
