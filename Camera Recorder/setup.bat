@echo off
set "SCRIPT_PATH=D:\CameraArchive\compile_yesterday.py"
set "PYTHON_PATH=C:\Users\cwj67\AppData\Local\Programs\Python\Python313\python.exe"

schtasks /create ^
 /tn "Compile Yesterday Camera Video" ^
 /tr "\"%PYTHON_PATH%\" \"%SCRIPT_PATH%\"" ^
 /sc daily ^
 /st 00:49 ^
 /ru SYSTEM ^
 /rl HIGHEST ^
 /f

echo Scheduled compile_yesterday.py to run daily at 12:07 AM.
pause





