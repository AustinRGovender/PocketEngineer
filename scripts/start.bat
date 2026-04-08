@echo off
echo ============================================
echo   PocketEngineer - Starting Services
echo ============================================
echo.

echo [1/2] Starting API server on port 8000...
start "PocketEngineer API" /B cmd /c "cd /d "%~dp0..\api" && pip install -e . 2>nul && uvicorn pocket_engineer_api.main:app --host 0.0.0.0 --port 8000 --reload"

echo [2/2] Starting UI dev server on port 5173...
cd /d "%~dp0..\ui"
call npm install 2>nul
call npm run dev

echo.
echo PocketEngineer is running:
echo   API:  http://localhost:8000
echo   UI:   http://localhost:5173
echo   Docs: http://localhost:8000/docs
