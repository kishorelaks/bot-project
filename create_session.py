"""
Run this ONCE to create your user session file.
After this, the main bot can scan group history.

Usage:
    python create_session.py
"""
import asyncio
import sys

asyncio.set_event_loop(asyncio.new_event_loop())

from pyrogram import Client
from config import Config

print("=" * 50)
print("   Kishore's File Bot — One-Time User Login")
print("=" * 50)
print()
print("This will log in with YOUR Telegram account")
print("to allow the bot to scan group history.")
print()
print("⚠️  When asked for 'phone number', enter:")
print("    +91XXXXXXXXXX  (your Indian mobile number)")
print()
print("⚠️  Do NOT enter the bot token here.")
print("=" * 50)
print()

async def create_session():
    app = Client(
        "user_session",
        api_id=Config.API_ID,
        api_hash=Config.API_HASH
        # No bot_token — this logs in as YOUR personal account
    )
    async with app:
        me = await app.get_me()
        print()
        print(f"✅ Logged in as: {me.first_name} (@{me.username})")
        print(f"✅ Session file created: user_session.session")
        print()
        print("You can now run restart_bot.bat to start the bot.")
        print("Then send /index to scan your group history.")

asyncio.get_event_loop().run_until_complete(create_session())
