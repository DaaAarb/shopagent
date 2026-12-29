@echo off
rem Doble clic para arrancar ShopAgent (ver scripts/shopagent.ps1).
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\shopagent.ps1" start %*
if errorlevel 1 pause
