import os

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
DATABASE_PATH = os.getenv("DATABASE_PATH", "data/bot.sqlite3")
BOT_NAME = os.getenv("BOT_NAME", "QR Studio")
