@echo off
rem Double-click to try the GTN 750 panel without X-Plane (demo mode).
title GTN 750 demo
cd /d "%~dp0"
where py >nul 2>nul && (set "PYTHON=py -3") || (set "PYTHON=python")
echo Starting the GTN 750 panel in demo mode. Close this window to stop it.
echo.
%PYTHON% server.py --demo
echo.
echo The panel stopped. If you see an error above about Python, install it from
echo https://www.python.org/downloads/ and tick "Add python.exe to PATH".
pause
