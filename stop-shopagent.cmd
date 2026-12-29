@echo off
rem Doble clic para apagar ShopAgent (ver scripts/shopagent.ps1).
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\shopagent.ps1" stop %*
if errorlevel 1 pause
