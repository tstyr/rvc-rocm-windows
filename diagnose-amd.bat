@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\launch-amd.ps1" diagnose %*
exit /b %errorlevel%
