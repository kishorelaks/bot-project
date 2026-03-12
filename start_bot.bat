@echo off
echo === Starting Telegram File Fetch Bot ===
echo === Checking Python...
python --version
echo === Installing requirements...
pip install -q pyrogram tgcrypto python-dotenv
echo === Checking config...
python check_vars.py
echo === Launching bot (Ctrl+C to stop) ===
python main.py
pause
