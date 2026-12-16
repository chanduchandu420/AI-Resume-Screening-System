@echo off
TITLE AI Resume Screening System - Launcher
COLOR 0A

echo ======================================================================
echo   AI-POWERED RESUME SCREENING AND JOB DESCRIPTION MATCHING SYSTEM
echo   Final Year Project (FYP) Demonstration Launcher
echo ======================================================================
echo.

cd /d "%~dp0"

echo [1/3] Checking Python Virtual Environment...
if not exist "venv\Scripts\python.exe" (
    echo [ERROR] Virtual environment not found in .\venv!
    echo Please create the virtual environment using: python -m venv venv
    pause
    exit /b 1
)

echo [2/3] Launching FastAPI Backend Server on http://127.0.0.1:8000...
start "AI Resume Screening - FastAPI Backend" cmd /k ".\venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload"

echo [3/3] Launching React Vite Frontend on http://localhost:5173...
start "AI Resume Screening - React Frontend" cmd /k "npm --prefix frontend run dev"

echo.
echo ======================================================================
echo   System servers launched successfully in separate terminal windows!
echo   - Backend API:    http://127.0.0.1:8000
echo   - Swagger Docs:   http://127.0.0.1:8000/docs
echo   - Frontend UI:    http://localhost:5173
echo ======================================================================
echo.
echo Opening browser in 3 seconds...
timeout /t 3 >nul
start http://localhost:5173

exit /b 0
