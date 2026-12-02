@echo off
call "%~dp0project.bat" start %*
exit /b %errorlevel%
