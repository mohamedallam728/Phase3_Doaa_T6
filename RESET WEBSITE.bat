@echo off
title Smart Campus Parking - RESET
cd /d "%~dp0"

echo.
echo  This closes the running website, DELETES all saved website data
echo  (vehicles, permits, fines, passes, logs) and starts it again clean.
echo  The five demo accounts are created again automatically.
echo.
if not defined RESET_NO_ASK (
    choice /c YN /n /m "  Reset now? [Y/N] "
    if errorlevel 2 exit /b 0
)

rem ---- close the running server (and the window it was started from) ----
powershell -NoProfile -Command "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object { $_.CommandLine -like '*campus_parking.web*' } | ForEach-Object { $parent = Get-Process -Id $_.ParentProcessId -ErrorAction SilentlyContinue; Stop-Process -Id $_.ProcessId -Force; if ($parent -and $parent.ProcessName -eq 'cmd' -and $parent.Id -ne $PID) { Stop-Process -Id $parent.Id -Force -ErrorAction SilentlyContinue } }"

rem ---- delete the stored data ----
del /q "campus_parking_data.json" "campus_parking_data.json.tmp" "campus_parking_demo.json" "campus_parking_demo.json.tmp" 2>nul

echo.
echo  Data deleted. Starting the website again...
call "%~dp0START WEBSITE.bat"
