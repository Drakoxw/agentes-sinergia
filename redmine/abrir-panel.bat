@echo off
rem Windows: doble clic para abrir el panel. Usa Node; si no esta instalado, usa PowerShell.
cd /d "%~dp0"
where node >nul 2>nul
if errorlevel 1 goto ps
node panel.mjs
if errorlevel 1 pause
exit /b
:ps
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0panel.ps1"
if errorlevel 1 pause
