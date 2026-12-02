@echo off
call "%~dp0project.bat" smoke %*
exit /b %errorlevel%
