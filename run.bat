@echo off
setlocal
cd /d "%~dp0"
python setx-tui.py %*
if errorlevel 1 (
    echo.
    pause
)
endlocal
