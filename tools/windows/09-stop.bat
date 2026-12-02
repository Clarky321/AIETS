@echo off
call "%~dp0project.bat" stop %*
exit /b %errorlevel%
