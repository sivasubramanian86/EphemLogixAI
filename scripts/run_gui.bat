@echo off
REM EphemLogixAI - Windows Batch GUI Launcher
title EphemLogixAI - Research Studio
cd /d "%~dp0.."
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run_gui.ps1"
pause
