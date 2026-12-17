@echo off
setlocal
py -3 "%~dp0Install-TB371FC.py" %*
set "rc=%ERRORLEVEL%"
echo.
echo Installer exit code: %rc%
pause
exit /b %rc%
