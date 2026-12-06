@echo off
pwsh.exe -NoProfile -File "%~dp0InstrumentCenter.ps1" gui
exit /b %errorlevel%
