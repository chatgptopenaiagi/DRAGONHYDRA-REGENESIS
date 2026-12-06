@echo off
setlocal
call "C:\Program Files\Microsoft Visual Studio\18\Community\Common7\Tools\VsDevCmd.bat" -no_logo -arch=x64 -host_arch=x64 >nul
if errorlevel 1 exit /b 1
cl.exe /nologo /EHsc /O2 /Fe:native_reference.exe "%~dp0native_reference.cpp" /link odbc32.lib >nul
if errorlevel 1 exit /b 1
native_reference.exe
exit /b %errorlevel%
