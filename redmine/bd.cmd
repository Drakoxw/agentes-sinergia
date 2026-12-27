@echo off
rem Windows: bd.cmd probar
node "%~dp0bd.mjs" %*
exit /b %errorlevel%
