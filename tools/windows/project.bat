@echo off
setlocal
where py.exe >nul 2>nul
if errorlevel 1 (
    python "%~dp0..\..\scripts\project.py" %*
) else (
    py -3.13 "%~dp0..\..\scripts\project.py" %*
)
exit /b %errorlevel%
