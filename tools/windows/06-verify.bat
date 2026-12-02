@echo off
call "%~dp0project.bat" verify %*
exit /b %errorlevel%
