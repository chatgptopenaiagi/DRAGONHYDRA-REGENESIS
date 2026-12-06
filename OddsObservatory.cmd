@echo off
"%LOCALAPPDATA%\Microsoft\WindowsApps\pwsh.exe" -NoProfile -File "%~dp0OddsObservatory.ps1" show
exit /b %errorlevel%
