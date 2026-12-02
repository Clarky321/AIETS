@echo off
call "%~dp0project.bat" restart %*
exit /b %errorlevel%
