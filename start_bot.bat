@echo off
REM ============================================================
REM  Telegram DeepSeek Bot - launcher
REM  Auto-detects its own folder, so you can place it anywhere.
REM ============================================================

REM Switch to UTF-8 codepage (so Russian in .env / output displays correctly)
chcp 65001 >nul

REM --- Auto-detect folder: cd to where this .bat file lives ---
cd /d "%~dp0"

title Telegram DeepSeek Bot

echo.
echo ============================================
echo  Telegram DeepSeek Bot launcher
echo  Folder: %CD%
echo ============================================
echo.

REM --- Check 1: bot.py exists in current folder? ---
if not exist "bot.py" (
    echo [ERROR] bot.py not found in current folder:
    echo   %CD%
    echo.
    echo Put start_bot.bat in the same folder as bot.py
    echo and run it again from there.
    echo.
    pause
    exit /b 1
)

REM --- Check 2: venv exists? ---
if not exist "venv\Scripts\activate.bat" (
    echo [ERROR] Virtual environment not found.
    echo.
    echo Run these commands ONCE in this folder:
    echo   python -m venv venv
    echo   venv\Scripts\activate
    echo   pip install -r requirements.txt
    echo.
    pause
    exit /b 1
)

REM --- Check 3: .env exists? ---
if not exist ".env" (
    echo [ERROR] .env file not found.
    echo.
    echo Copy .env.example to .env
    echo and put your TELEGRAM_TOKEN and DEEPSEEK_API_KEY inside.
    echo See README.md for details.
    echo.
    pause
    exit /b 1
)

REM --- Activate venv and run bot ---
call venv\Scripts\activate.bat

echo.
echo ============================================
echo  Starting bot... Do NOT close this window.
echo  To stop: press Ctrl+C
echo ============================================
echo.

python bot.py

REM --- If we got here, bot exited. Keep window open. ---
echo.
echo ============================================
echo  Bot stopped. See error above if any.
echo ============================================
echo.
pause
