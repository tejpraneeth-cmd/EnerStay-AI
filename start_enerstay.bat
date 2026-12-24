@echo off
setlocal
set "PROJECT_DIR=%~dp0"
if not exist "%PROJECT_DIR%.venv\Scripts\python.exe" (
    echo [ERROR] Virtual environment not found in "%PROJECT_DIR%.venv".
    echo Please run: uv venv --python 3.12 .venv ^&^& uv pip install -r requirements-lock.txt
    pause
    exit /b 1
)
"%PROJECT_DIR%.venv\Scripts\python.exe" "%PROJECT_DIR%scripts\launch_enerstay.py"
if errorlevel 1 (
    echo.
    echo EnerStay AI failed to start. See error message above.
    pause
    exit /b 1
)
endlocal
