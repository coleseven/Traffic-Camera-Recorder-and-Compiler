@echo off
:: Set full path to Python script
set SCRIPT_PATH=D:\CameraArchive\recorder.py

:: Ensure Python is in PATH, or use full path to python.exe
echo Starting recorder from %SCRIPT_PATH%
python "%SCRIPT_PATH%"

:: If the script exits, wait and restart
echo Recorder exited or crashed. Restarting in 5 seconds...
timeout /t 5 >nul
goto :start


