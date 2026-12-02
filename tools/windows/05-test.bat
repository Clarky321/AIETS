@echo off
call "%~dp0project.bat" test %*
exit /b %errorlevel%
