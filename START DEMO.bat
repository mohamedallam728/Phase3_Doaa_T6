@echo off
title Smart Campus Parking - DEMO (sample data)
cd /d "%~dp0"

rem ---- find Python (py launcher, then a normal install, then PATH) ----
set "PY="
where py >nul 2>nul && set PY=py -3
if not defined PY for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python3*") do if exist "%%D\python.exe" set PY="%%D\python.exe"
if not defined PY for /d %%D in ("%ProgramFiles%\Python3*") do if exist "%%D\python.exe" set PY="%%D\python.exe"
if not defined PY python -c "import sys" >nul 2>nul && set PY=python

if not defined PY (
    echo.
    echo  Python 3.10 or newer was not found on this computer.
    echo  Install it from https://www.python.org/downloads/ and run this file again.
    echo.
    pause
    exit /b 1
)

echo.
echo  ============================================================
echo    Smart Campus Parking - DEMO with sample data
echo    (the demo data is rebuilt fresh every time you start this file)
echo.
echo    Website:  http://127.0.0.1:8000
echo.
echo    Keep this window open while you use the website.
echo    To stop the server: close this window or press Ctrl+C.
echo  ============================================================
echo.

rem ---- open the browser 2 seconds after the server starts ----
if not defined NO_BROWSER start "" /b cmd /c "ping -n 3 127.0.0.1 >nul & start http://127.0.0.1:8000"

%PY% -m campus_parking.web --port 8000 --demo

echo.
echo  The server has stopped. If it stopped immediately, port 8000 may already
echo  be in use (is another server or demo window still open?).
echo.
pause
