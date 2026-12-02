@echo off
call "%~dp0project.bat" logs %*
exit /b %errorlevel%
