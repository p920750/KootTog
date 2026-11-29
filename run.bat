@echo off
title KootTog - High-Velocity Feature Flag Engine
echo ========================================================
echo   Starting KootTog Engine & Demo Consumer App
echo ========================================================
echo.

:: Ensure python is available
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python is not installed or not in PATH.
    pause
    exit /b 1
)

:: Install requirements if needed
echo [1/3] Checking dependencies...
python -m pip install -q -r requirements.txt

:: Launch KootTog Backend (Port 8080)
echo [2/3] Launching KootTog Control Plane on http://localhost:8080...
start "KootTog Backend (8080)" cmd /c "python -m uvicorn backend.main:app --host 127.0.0.1 --port 8080 --reload"

:: Launch KootStore Demo App (Port 5000)
echo [3/3] Launching KootStore Consumer App on http://localhost:5000...
start "KootStore Consumer (5000)" cmd /c "python demo_app.py"

:: Wait 2 seconds for socket bind and open browser
timeout /t 2 /nobreak >nul
echo.
echo Opening KootTog Dashboard in default browser...
start http://localhost:8080

echo.
echo ========================================================
echo   All systems running!
echo   - KootTog Dashboard:  http://localhost:8080
echo   - A/B Simulator:      http://localhost:8080/simulator
echo   - Audit & .env:       http://localhost:8080/audit
echo   - Demo Consumer App:  http://localhost:5000
echo ========================================================
echo Close the individual command windows to stop the servers.
pause
