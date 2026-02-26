@echo off
echo ========================================
echo   PROJECT_IO - Starting All Services
echo ========================================
echo.

:: Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH
    echo Please install Python 3.9+ from https://python.org
    pause
    exit /b 1
)

:: Check if Node.js is installed
node --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Node.js is not installed or not in PATH
    echo Please install Node.js 18+ from https://nodejs.org
    pause
    exit /b 1
)

:: Install Python dependencies if needed
echo [1/4] Checking Python dependencies...
cd scraper
pip install -r requirements.txt -q
cd ..

:: Install Node.js dependencies if needed
echo [2/4] Checking Node.js dependencies...
if not exist "node_modules" (
    npm install
)

:: Start Python Scraper Service in new window
echo [3/4] Starting Python Scraper Service (port 5000)...
start "PROJECT_IO - Scraper" cmd /k "cd scraper && python app.py"

:: Wait a moment for scraper to start
timeout /t 3 /nobreak >nul

:: Start Node.js Backend in new window
echo [4/4] Starting Node.js Backend (port 3210)...
start "PROJECT_IO - Backend" cmd /k "npm run dev"

:: Start Frontend in new window
echo [5/4] Starting Frontend (port 3000)...
cd ../frontend
if not exist "node_modules" (
    npm install
)
start "PROJECT_IO - Frontend" cmd /k "npm run dev"
cd ../project_io

echo.
echo ========================================
echo   All services started!
echo ========================================
echo.
echo   Backend API:  http://localhost:3210
echo   Scraper API:  http://localhost:5000
echo   Frontend:     http://localhost:3000
echo.
echo   Press any key to open the frontend...
echo ========================================
pause >nul

:: Open browser
start http://localhost:3000
