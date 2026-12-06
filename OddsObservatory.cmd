@echo off
powershell.exe -NoProfile -File "%~dp0OddsObservatory.ps1" show
exit /b %errorlevel%
