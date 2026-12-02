@echo off
call "%~dp0project.bat" status %*
exit /b %errorlevel%
