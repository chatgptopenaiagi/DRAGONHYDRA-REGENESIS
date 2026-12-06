@echo off
where pwsh.exe >nul 2>nul
if errorlevel 1 (
    powershell.exe -NoLogo -NoProfile -File "%~dp0ProviderCenter.ps1" show
) else (
    pwsh.exe -NoLogo -NoProfile -File "%~dp0ProviderCenter.ps1" show
)
exit /b %errorlevel%
