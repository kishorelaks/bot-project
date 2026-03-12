import asyncio
import sys

# Fix for Python 3.14+
asyncio.set_event_loop(asyncio.new_event_loop())

import logging
import sqlite3
import os
from datetime import datetime
from pyrogram import Client, filters, enums, idle
from pyrogram.types import Message
from config import Config

# ── Logging ────────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler("bot.log", encoding="utf-8"),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# ── Config check ───────────────────────────────────────────────────────────────
for key, val in [("API_ID", Config.API_ID), ("API_HASH", Config.API_HASH),
                 ("BOT_TOKEN", Config.BOT_TOKEN), ("OWNER_ID", Config.OWNER_ID),
                 ("GROUP_ID", Config.GROUP_ID)]:
    if not val:
        logger.error(f"Missing {key} in .env — aborting.")
        sys.exit(1)

GROUP_ID = int(Config.GROUP_ID)
OWNER_ID = Config.OWNER_ID
DB_PATH = "files.db"

# ── Database ───────────────────────────────────────────────────────────────────
def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS files (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            file_id     TEXT NOT NULL,
            file_name   TEXT,
            file_type   TEXT,
            file_size   INTEGER,
            message_id  INTEGER,
            caption     TEXT,
            indexed_at  TEXT
        )
    """)
    conn.commit()
    conn.close()
    logger.info(f"Database ready: {DB_PATH}")

def save_file(file_id, file_name, file_type, file_size, message_id, caption=""):
    """Save a file record to the database (ignore duplicates by message_id)."""
    conn = sqlite3.connect(DB_PATH)
    try:
        existing = conn.execute(
            "SELECT id FROM files WHERE message_id = ?", (message_id,)
        ).fetchone()
        if not existing:
            conn.execute("""
                INSERT INTO files (file_id, file_name, file_type, file_size, message_id, caption, indexed_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (file_id, file_name or "", file_type, file_size or 0,
                  message_id, caption or "", datetime.now().isoformat()))
            conn.commit()
            logger.info(f"Indexed: [{file_type}] {file_name} (msg_id={message_id})")
    finally:
        conn.close()

def search_files(query: str):
    """Search files by name or caption (case-insensitive)."""
    conn = sqlite3.connect(DB_PATH)
    q = f"%{query.lower()}%"
    rows = conn.execute("""
        SELECT file_id, file_name, file_type, file_size, message_id, caption
        FROM files
        WHERE LOWER(file_name) LIKE ? OR LOWER(caption) LIKE ?
        ORDER BY id DESC
        LIMIT 10
    """, (q, q)).fetchall()
    conn.close()
    return rows

def get_stats():
    """Return count of indexed files."""
    conn = sqlite3.connect(DB_PATH)
    count = conn.execute("SELECT COUNT(*) FROM files").fetchone()[0]
    conn.close()
    return count

def extract_file_info(message: Message):
    """Extract file metadata from any message type."""
    if message.document:
        m = message.document
        return m.file_id, m.file_name, "document", m.file_size
    elif message.video:
        m = message.video
        name = m.file_name or f"video_{message.id}.mp4"
        return m.file_id, name, "video", m.file_size
    elif message.audio:
        m = message.audio
        name = m.file_name or m.title or f"audio_{message.id}.mp3"
        return m.file_id, name, "audio", m.file_size
    elif message.voice:
        m = message.voice
        return m.file_id, f"voice_{message.id}.ogg", "voice", m.file_size
    elif message.photo:
        m = message.photo
        return m.file_id, f"photo_{message.id}.jpg", "photo", m.file_size
    elif message.video_note:
        m = message.video_note
        return m.file_id, f"videonote_{message.id}.mp4", "video_note", m.file_size
    elif message.sticker:
        m = message.sticker
        return m.file_id, f"sticker_{message.id}.webp", "sticker", m.file_size
    return None, None, None, None

# ── Pyrogram Bot ───────────────────────────────────────────────────────────────
app = Client(
    "bot_session",
    api_id=Config.API_ID,
    api_hash=Config.API_HASH,
    bot_token=Config.BOT_TOKEN
)

def is_owner(message: Message) -> bool:
    return message.from_user is not None and message.from_user.id == OWNER_ID

# ── Auto-index new files posted in the group ───────────────────────────────────
@app.on_message(filters.chat(GROUP_ID))
async def index_group_files(client: Client, message: Message):
    file_id, file_name, file_type, file_size = extract_file_info(message)
    if file_id:
        caption = message.caption or ""
        save_file(file_id, file_name, file_type, file_size, message.id, caption)

# ── /start ─────────────────────────────────────────────────────────────────────
@app.on_message(filters.command("start") & filters.private)
async def start_command(client: Client, message: Message):
    logger.info(f"/start from {message.from_user.id}")
    if not is_owner(message):
        await message.reply_text("❌ This bot is private.")
        return
    count = get_stats()
    await message.reply_text(
        f"👋 **Hey Kishore!** I'm your personal File Fetch Bot.\n\n"
        f"📦 **{count}** files indexed from your group.\n\n"
        f"Just type a filename (or part of it) to search and receive files.\n\n"
        f"Commands:\n"
        f"• `/index` — Scan all group history now\n"
        f"• `/stats` — Show indexed file count\n"
        f"• `/help` — Show help",
        parse_mode=enums.ParseMode.MARKDOWN
    )

# ── /stats ─────────────────────────────────────────────────────────────────────
@app.on_message(filters.command("stats") & filters.private)
async def stats_command(client: Client, message: Message):
    if not is_owner(message):
        return
    count = get_stats()
    await message.reply_text(
        f"📊 **Index Stats**\n\n"
        f"📁 Total files indexed: **{count}**\n"
        f"💾 Database: `{DB_PATH}`",
        parse_mode=enums.ParseMode.MARKDOWN
    )

# ── /help ──────────────────────────────────────────────────────────────────────
@app.on_message(filters.command("help") & filters.private)
async def help_command(client: Client, message: Message):
    if not is_owner(message):
        return
    await message.reply_text(
        "📖 **How to use:**\n\n"
        "1️⃣ Upload files to your group (bot auto-indexes them)\n"
        "2️⃣ Type any filename or keyword here\n"
        "3️⃣ Bot sends you the matching files\n\n"
        "🔎 Example searches:\n"
        "• `varisu`\n"
        "• `Sivakarthikeyan.mp4`\n"
        "• `certificate`\n\n"
        "📌 Use `/index` to scan all existing group history.",
        parse_mode=enums.ParseMode.MARKDOWN
    )

# ── /index — Scan full group history (requires user session) ──────────────────
@app.on_message(filters.command("index") & filters.private)
async def index_command(client: Client, message: Message):
    if not is_owner(message):
        return

    # Check if user session exists
    if not os.path.exists("user_session.session"):
        await message.reply_text(
            "⚠️ **User session not found!**\n\n"
            "To scan group history, run this command in your cmd window:\n"
            "```\npython create_session.py\n```\n"
            "Follow the instructions to log in with your phone number.\n"
            "Then restart the bot and try `/index` again.\n\n"
            "📌 **Note:** Auto-indexing of NEW files already works — "
            "any file uploaded to the group from now on will be indexed automatically.",
            parse_mode=enums.ParseMode.MARKDOWN
        )
        return

    status = await message.reply_text(
        "⏳ Scanning group history… This may take a while for large groups.",
        parse_mode=enums.ParseMode.MARKDOWN
    )
    count = 0
    try:
        # Use user_session to scan history (bots cannot read history)
        user_client = Client(
            "user_session",
            api_id=Config.API_ID,
            api_hash=Config.API_HASH
        )
        async with user_client:
            async for msg in user_client.get_chat_history(GROUP_ID):
                file_id, file_name, file_type, file_size = extract_file_info(msg)
                if file_id:
                    caption = msg.caption or ""
                    save_file(file_id, file_name, file_type, file_size, msg.id, caption)
                    count += 1
                    if count % 100 == 0:
                        await status.edit_text(
                            f"⏳ Indexed **{count}** files so far…",
                            parse_mode=enums.ParseMode.MARKDOWN
                        )

        total = get_stats()
        await status.edit_text(
            f"✅ Done! Indexed **{count}** new files.\n"
            f"📦 Total in database: **{total}**",
            parse_mode=enums.ParseMode.MARKDOWN
        )
    except Exception as e:
        logger.error(f"Index error: {e}", exc_info=True)
        await status.edit_text(
            f"❌ Error during indexing: `{e}`",
            parse_mode=enums.ParseMode.MARKDOWN
        )

# ── Text search ────────────────────────────────────────────────────────────────
@app.on_message(filters.text & filters.private & ~filters.command(["start", "help", "stats", "index"]))
async def search_handler(client: Client, message: Message):
    logger.info(f"Search from {message.from_user.id}: {message.text!r}")
    if not is_owner(message):
        return

    query = message.text.strip()
    if not query:
        return

    status = await message.reply_text(
        f"🔍 Searching for **{query}**…",
        parse_mode=enums.ParseMode.MARKDOWN
    )

    results = search_files(query)

    if not results:
        await status.edit_text(
            f"😔 No files found matching **{query}**.\n\n"
            f"💡 Try `/index` to scan group history first.",
            parse_mode=enums.ParseMode.MARKDOWN
        )
        return

    await status.edit_text(
        f"✅ Found **{len(results)}** result(s) for **{query}**. Sending…",
        parse_mode=enums.ParseMode.MARKDOWN
    )

    for row in results:
        file_id, file_name, file_type, file_size, msg_id, caption = row
        try:
            size_str = f"{file_size // 1024 // 1024} MB" if file_size and file_size > 1024*1024 else f"{file_size // 1024} KB" if file_size else "?"
            cap = f"📁 `{file_name}`\n🗂 {file_type} • {size_str}"
            if file_type == "document":
                await client.send_document(message.chat.id, file_id, caption=cap, parse_mode=enums.ParseMode.MARKDOWN)
            elif file_type == "video":
                await client.send_video(message.chat.id, file_id, caption=cap, parse_mode=enums.ParseMode.MARKDOWN)
            elif file_type == "audio":
                await client.send_audio(message.chat.id, file_id, caption=cap, parse_mode=enums.ParseMode.MARKDOWN)
            elif file_type == "photo":
                await client.send_photo(message.chat.id, file_id, caption=cap, parse_mode=enums.ParseMode.MARKDOWN)
            elif file_type in ("voice", "video_note", "sticker"):
                await client.send_document(message.chat.id, file_id, caption=cap, parse_mode=enums.ParseMode.MARKDOWN)
        except Exception as e:
            logger.warning(f"Failed to send file_id={file_id}: {e}")

    await status.delete()

# ── Main ───────────────────────────────────────────────────────────────────────
async def main():
    init_db()
    async with app:
        me = await app.get_me()
        logger.info(f"✅ Bot logged in as @{me.username}")
        try:
            chat = await app.get_chat(GROUP_ID)
            logger.info(f"✅ Group resolved: '{chat.title}'")
        except Exception as e:
            logger.error(f"❌ Could not resolve group: {e}")
        logger.info("✅ Bot is ready! Waiting for messages…")
        await idle()

if __name__ == "__main__":
    loop = asyncio.get_event_loop()
    loop.run_until_complete(main())
