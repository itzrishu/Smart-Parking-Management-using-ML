@echo off
echo ============================================
echo  Smart Parking Management System - LPU CA2
echo ============================================
echo.

:: Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found. Please install Python 3.10+
    pause
    exit /b 1
)

:: Install dependencies
echo [1/4] Installing Python dependencies...
pip install -r requirements.txt --quiet
if errorlevel 1 (
    echo [ERROR] Failed to install dependencies
    pause
    exit /b 1
)

:: Create uploads folder
echo [2/4] Creating required directories...
if not exist "static\uploads" mkdir "static\uploads"
if not exist "ml\models" mkdir "ml\models"

:: Seed database
echo [3/4] Seeding MongoDB with sample data...
python database/seed_data.py
if errorlevel 1 (
    echo [WARNING] Seeding failed - MongoDB may not be running
)

:: Start Flask
echo [4/4] Starting Flask application...
echo.
echo  ==> Application running at: http://localhost:5000
echo  ==> Press Ctrl+C to stop
echo.
python app.py

pause
