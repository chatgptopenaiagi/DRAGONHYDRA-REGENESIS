@echo off
powershell.exe -NoProfile -File "%~dp0Commander.ps1" gui
exit /b %errorlevel%
