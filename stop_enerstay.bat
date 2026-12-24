@echo off
setlocal
set "PROJECT_DIR=%~dp0"
set "PID_FILE=%PROJECT_DIR%.enerstay.pid"
if not exist "%PID_FILE%" (
    echo [INFO] No .enerstay.pid file found. EnerStay AI launcher is not tracking an active server.
    exit /b 0
)
set /p ENERSTAY_PID=<"%PID_FILE%"
echo [INFO] Stopping EnerStay AI server (PID %ENERSTAY_PID%)...
taskkill /PID %ENERSTAY_PID% /T /F >nul 2>&1
del /q "%PID_FILE%" >nul 2>&1
echo [OK] EnerStay AI stopped cleanly.
endlocal
