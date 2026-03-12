@echo off
echo ============================================
echo   Stopping all running bot processes...
echo ============================================
taskkill /F /IM python.exe >nul 2>&1
taskkill /F /IM python3.exe >nul 2>&1
timeout /t 2 /nobreak >nul

echo ============================================
echo   Cleaning old session files...
echo ============================================
if exist bot_session.session del /f /q bot_session.session
if exist file_fetch_bot.session del /f /q file_fetch_bot.session
if exist user_session.session del /f /q user_session.session

echo ============================================
echo   Installing dependencies...
echo ============================================
pip install -q pyrogram tgcrypto python-dotenv

echo ============================================
echo   Starting bot...
echo ============================================
echo.
echo [BOT COMMANDS]
echo /start  - Welcome message + file count
echo /index  - Scan ALL group history into database
echo /stats  - Show how many files are indexed
echo Type any filename to search and receive files
echo.
echo Press Ctrl+C to stop the bot.
echo ============================================
python main.py
pause
