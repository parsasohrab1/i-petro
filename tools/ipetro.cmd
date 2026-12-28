@echo off
setlocal
rem Starts the existing i-Petro instance or runs the owner management CLI.
rem ExecutionPolicy applies only to this PowerShell process.
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0ipetro.ps1" %*
exit /b %ERRORLEVEL%
