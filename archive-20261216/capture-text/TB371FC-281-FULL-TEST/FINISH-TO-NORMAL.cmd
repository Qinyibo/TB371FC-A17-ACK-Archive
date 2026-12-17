@echo off
setlocal
py -3 "%~dp0Install-TB371FC.py" --finish %*
set "rc=%ERRORLEVEL%"
echo.
echo Finalizer exit code: %rc%
pause
exit /b %rc%
