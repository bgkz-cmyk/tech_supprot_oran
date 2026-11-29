@echo off
REM ============================================================
REM  Debug diagnostics for Telegram DeepSeek Bot
REM  Run this if start_bot.bat doesn't work.
REM  Window stays open at the end.
REM ============================================================

chcp 65001 >nul
cd /d "%~dp0"
title DeepSeek Bot - Debug

echo.
echo ============================================
echo  DEBUG: Step-by-step diagnostics
echo ============================================
echo.

echo [Step 1] Current folder:
echo  %CD%
echo.

echo [Step 2] Files in this folder:
echo --------------------------------------------
dir /b
echo.

echo [Step 3] Where is python?
echo --------------------------------------------
where python
echo.

echo [Step 4] Python version:
echo --------------------------------------------
python --version
echo.

echo [Step 5] Is venv folder present?
echo --------------------------------------------
if exist "venv\Scripts\activate.bat" (
    echo  YES - venv found
) else (
    echo  NO - venv not found. Run: python -m venv venv
    echo  Then:  venv\Scripts\activate
    echo  Then:  pip install -r requirements.txt
)
echo.

echo [Step 6] Is .env present?
echo --------------------------------------------
if exist ".env" (
    echo  YES - .env found
) else (
    echo  NO - .env not found. Copy .env.example to .env
)
echo.

echo [Step 7] Is bot.py present?
echo --------------------------------------------
if exist "bot.py" (
    echo  YES - bot.py found
) else (
    echo  NO - bot.py not found in this folder!
)
echo.

echo [Step 8] Check .env contents (TELEGRAM_TOKEN and DEEPSEEK_API_KEY set?)
echo --------------------------------------------
if exist ".env" (
    findstr /b "TELEGRAM_TOKEN" .env | findstr /v "^#" > nul
    if errorlevel 1 (
        echo  WARNING: TELEGRAM_TOKEN not set in .env
    ) else (
        echo  TELEGRAM_TOKEN: present
    )
    findstr /b "DEEPSEEK_API_KEY" .env | findstr /v "^#" > nul
    if errorlevel 1 (
        echo  WARNING: DEEPSEEK_API_KEY not set in .env
    ) else (
        echo  DEEPSEEK_API_KEY: present
    )
) else (
    echo  .env not found - skip
)
echo.

echo [Step 9] Can we reach DeepSeek API? (internet check)
echo --------------------------------------------
echo  Sending test request to api.deepseek.com...
curl -s -o nul -w "  HTTP status: %%{http_code}\n" -m 10 https://api.deepseek.com
echo  (status 000 = no internet or DNS issue; 401/404 = reachable, auth not checked here)
echo.

echo ============================================
echo  End of diagnostics. Press any key to close.
echo ============================================
pause >nul
