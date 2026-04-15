import aiosqlite
from src.core.config import DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS books (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    author TEXT,
    filepath TEXT NOT NULL,
    format TEXT NOT NULL CHECK(format IN ('epub', 'pdf')),
    cover_image BLOB,
    total_chapters INTEGER DEFAULT 0,
    parsing_status TEXT DEFAULT 'pending' CHECK(parsing_status IN ('pending', 'parsing', 'parsed', 'error')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS characters (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    book_id INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    voice_id TEXT,
    voice_preview_url TEXT,
    is_narrator BOOLEAN DEFAULT FALSE,
    color TEXT DEFAULT '#888888',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(book_id, name)
);

CREATE TABLE IF NOT EXISTS segments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    book_id INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    chapter_index INTEGER NOT NULL,
    position INTEGER NOT NULL,
    segment_type TEXT NOT NULL CHECK(segment_type IN ('narration', 'dialogue', 'chapter_title')),
    text TEXT NOT NULL,
    character_id INTEGER REFERENCES characters(id),
    audio_cache_path TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS voices (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    language TEXT NOT NULL,
    gender TEXT,
    sample_url TEXT
);

CREATE TABLE IF NOT EXISTS reading_progress (
    book_id INTEGER PRIMARY KEY REFERENCES books(id) ON DELETE CASCADE,
    chapter_index INTEGER DEFAULT 0,
    segment_position INTEGER DEFAULT 0,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
"""


async def get_db() -> aiosqlite.Connection:
    db = await aiosqlite.connect(str(DB_PATH))
    db.row_factory = aiosqlite.Row
    await db.execute("PRAGMA foreign_keys = ON")
    return db


async def init_db():
    db = await get_db()
    try:
        await db.executescript(SCHEMA)
        await db.commit()
    finally:
        await db.close()
