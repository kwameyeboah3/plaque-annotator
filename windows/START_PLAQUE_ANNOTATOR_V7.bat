@echo off
setlocal
cd /d "%~dp0"
title Plaque Annotator v7 - Dataset V3
where py >nul 2>nul
if errorlevel 1 (
    echo Python Launcher 'py' is not installed or not on PATH.
    echo Install Python 3.10 or newer, then launch again.
    pause
    exit /b 1
)
echo Starting Plaque Annotator v7 (local-only mode)...
echo Your browser should open at http://127.0.0.1:8765
py -3 "%~dp0Plaque_Annotator_v7_Dataset_V3.py"
if errorlevel 1 (
    echo.
    echo The application stopped with an error. Check above for details.
    pause
)
endlocal
