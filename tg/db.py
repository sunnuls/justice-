# db.py — async SQLite
import aiosqlite
from datetime import datetime

DB_PATH = "bot_data.db"

async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                tg_id INTEGER PRIMARY KEY,
                username TEXT,
                first_seen TEXT,
                last_seen TEXT
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS files (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tg_id INTEGER,
                file_name TEXT,
                file_path TEXT,
                file_size INTEGER,
                content_type TEXT,
                received_at TEXT,
                FOREIGN KEY(tg_id) REFERENCES users(tg_id)
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS seeds (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tg_id INTEGER,
                source TEXT,
                words TEXT,
                word_count INTEGER,
                is_valid INTEGER,
                received_at TEXT,
                FOREIGN KEY(tg_id) REFERENCES users(tg_id)
            )
        """)
        await db.commit()

async def upsert_user(tg_id: int, username: str):
    now = datetime.now().isoformat()
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO users (tg_id, username, first_seen, last_seen) VALUES (?, ?, ?, ?) "
            "ON CONFLICT(tg_id) DO UPDATE SET last_seen=excluded.last_seen, username=excluded.username",
            (tg_id, username, now, now)
        )
        await db.commit()

async def add_file(tg_id: int, file_name: str, file_path: str, file_size: int, content_type: str):
    now = datetime.now().isoformat()
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "INSERT INTO files (tg_id, file_name, file_path, file_size, content_type, received_at) VALUES (?, ?, ?, ?, ?, ?)",
            (tg_id, file_name, file_path, file_size, content_type, now)
        )
        await db.commit()
        return cursor.lastrowid

async def add_seed(tg_id: int, source: str, words: str, word_count: int, is_valid: bool):
    now = datetime.now().isoformat()
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "INSERT INTO seeds (tg_id, source, words, word_count, is_valid, received_at) VALUES (?, ?, ?, ?, ?, ?)",
            (tg_id, source, words, word_count, int(is_valid), now)
        )
        await db.commit()
        return cursor.lastrowid

async def get_files_count():
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("SELECT COUNT(*) FROM files")
        row = await cursor.fetchone()
        return row[0]

async def get_seeds_count():
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("SELECT COUNT(*) FROM seeds")
        row = await cursor.fetchone()
        return row[0]

async def get_users_count():
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("SELECT COUNT(*) FROM users")
        row = await cursor.fetchone()
        return row[0]

async def get_files_page(page: int = 1, per_page: int = 10):
    offset = (page - 1) * per_page
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM files ORDER BY id DESC LIMIT ? OFFSET ?",
            (per_page, offset)
        )
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]

async def get_seeds_page(page: int = 1, per_page: int = 10):
    offset = (page - 1) * per_page
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM seeds ORDER BY id DESC LIMIT ? OFFSET ?",
            (per_page, offset)
        )
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]

async def get_file_by_id(file_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM files WHERE id = ?", (file_id,))
        row = await cursor.fetchone()
        return dict(row) if row else None

async def get_seed_by_id(seed_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM seeds WHERE id = ?", (seed_id,))
        row = await cursor.fetchone()
        return dict(row) if row else None