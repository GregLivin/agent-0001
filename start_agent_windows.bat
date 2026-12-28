@echo off
setlocal
cd /d "%~dp0"

echo ==========================================
echo       AGENT-0001 - MY CREW
echo ==========================================
echo Starting the local development services...
echo.

if not exist ".venv\Scripts\python.exe" (
  echo Python virtual environment not found.
  echo Create it first with: py -m venv .venv
  echo Then install dependencies with: .venv\Scripts\python -m pip install -r requirements.txt
  pause
  exit /b 1
)

if not exist "dashboard\frontend\node_modules" (
  echo Frontend packages are not installed.
  echo Run: cd dashboard\frontend ^&^& npm install
  pause
  exit /b 1
)

start "Agent-0001 API" cmd /k "cd /d ""%~dp0"" && .venv\Scripts\python.exe -m uvicorn agent.api.main:app --host 127.0.0.1 --port 8000"
start "Agent-0001 Dashboard" cmd /k "cd /d ""%~dp0dashboard\frontend"" && npm run dev"

timeout /t 4 /nobreak >nul
start "" "http://localhost:3000"
echo Agent-0001 development services launched.
echo Keep the two service windows open while using the local dashboard.
endlocal
