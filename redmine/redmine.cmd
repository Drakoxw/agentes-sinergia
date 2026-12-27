@echo off
rem Windows: redmine.cmd yo. Usa Node; si no esta instalado, usa la version de PowerShell.
where node >nul 2>nul
if errorlevel 1 goto ps
node "%~dp0redmine.mjs" %*
exit /b %errorlevel%
:ps
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0redmine.ps1" %*
exit /b %errorlevel%
