@echo off
call "%~dp0project.bat" doctor %*
exit /b %errorlevel%
