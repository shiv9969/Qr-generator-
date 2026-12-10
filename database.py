import os
import sqlite3
from config import DATABASE_PATH


def connect():
    folder = os.path.dirname(DATABASE_PATH)
    if folder:
        os.makedirs(folder, exist_ok=True)
    db = sqlite3.connect(DATABASE_PATH)
    db.row_factory = sqlite3.Row
    return db


def init_db():
    with connect() as db:
        db.execute('''CREATE TABLE IF NOT EXISTS upis (
            user_id INTEGER NOT NULL, upi_id TEXT NOT NULL, label TEXT NOT NULL,
            is_default INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY(user_id, upi_id))''')
        db.execute('''CREATE TABLE IF NOT EXISTS history (
            id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
            amount REAL NOT NULL, upi_id TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP)''')


def add_upi(user_id, upi_id, label):
    with connect() as db:
        exists = db.execute("SELECT COUNT(*) FROM upis WHERE user_id=?", (user_id,)).fetchone()[0]
        db.execute("INSERT OR REPLACE INTO upis(user_id,upi_id,label,is_default) VALUES(?,?,?,?)",
                   (user_id, upi_id, label, 1 if not exists else 0))


def get_upis(user_id):
    with connect() as db:
        return db.execute("SELECT * FROM upis WHERE user_id=? ORDER BY is_default DESC, label", (user_id,)).fetchall()


def set_default(user_id, upi_id):
    with connect() as db:
        db.execute("UPDATE upis SET is_default=0 WHERE user_id=?", (user_id,))
        db.execute("UPDATE upis SET is_default=1 WHERE user_id=? AND upi_id=?", (user_id, upi_id))


def delete_upi(user_id, upi_id):
    with connect() as db:
        db.execute("DELETE FROM upis WHERE user_id=? AND upi_id=?", (user_id, upi_id))
        row = db.execute("SELECT upi_id FROM upis WHERE user_id=? ORDER BY label LIMIT 1", (user_id,)).fetchone()
        if row:
            db.execute("UPDATE upis SET is_default=1 WHERE user_id=? AND upi_id=?", (user_id, row[0]))


def save_history(user_id, amount, upi_id):
    with connect() as db:
        db.execute("INSERT INTO history(user_id,amount,upi_id) VALUES(?,?,?)", (user_id, amount, upi_id))


def get_history(user_id, limit=10):
    with connect() as db:
        return db.execute("SELECT * FROM history WHERE user_id=? ORDER BY id DESC LIMIT ?", (user_id, limit)).fetchall()
