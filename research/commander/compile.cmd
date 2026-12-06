@echo off
setlocal
call "C:\Program Files\Microsoft Visual Studio\18\Community\Common7\Tools\VsDevCmd.bat" -no_logo -arch=x64 -host_arch=x64 >nul
if errorlevel 1 exit /b 1
cl.exe /nologo /EHsc /W4 /WX /O2 /Fe:fixture.exe "%~dp0forecast.cpp"
if errorlevel 1 exit /b 1
fixture.exe
exit /b %errorlevel%
