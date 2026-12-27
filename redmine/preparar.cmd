@echo off
rem Windows: revisa e instala lo que necesitan los agentes. Ej.: preparar.cmd -Agente flujo -Instalar
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0preparar.ps1" %*
exit /b %errorlevel%
