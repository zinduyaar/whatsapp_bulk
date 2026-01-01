@echo off
echo ==========================================
echo WhatsApp Bulk Sender - Setup
echo ==========================================
echo.

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo X Python not found. Please install Python 3.7+
    pause
    exit /b 1
)

echo [OK] Python found

REM Create virtual environment if not exists
if not exist ".venv" (
    echo [*] Creating virtual environment...
    python -m venv .venv
)

REM Activate and install dependencies
echo [*] Installing dependencies...
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip -q
pip install -r requirements.txt -q

echo.
echo [OK] Setup complete!
echo.
echo To run the sender:
echo   run.bat
echo.
pause
