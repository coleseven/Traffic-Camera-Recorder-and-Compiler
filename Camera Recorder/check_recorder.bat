@echo off
setlocal

:: Define the name of the Python executable to look for
set "PROCESS_NAME=python3.13.exe"

:: Path to your startup script
set "START_SCRIPT=C:\Users\cwj67\Desktop\CameraSystem_Installer (1)\start_recorder.bat"

:: Check if the process is running
tasklist /FI "IMAGENAME eq %PROCESS_NAME%" | find /I "%PROCESS_NAME%" >nul

if %errorlevel%==0 (
    echo %PROCESS_NAME% is running.
) else (
    echo %PROCESS_NAME% is NOT running. Launching recorder...
    start "" "%START_SCRIPT%"
)

endlocal
