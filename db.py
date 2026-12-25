import aiosqlite

DB_PATH = "bot_data.sqlite3"


async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "CREATE TABLE IF NOT EXISTS admins (user_id INTEGER PRIMARY KEY)"
        )
        await db.execute(
            "CREATE TABLE IF NOT EXISTS texts "
            "(section TEXT PRIMARY KEY, content TEXT NOT NULL)"
        )
        # Новая таблица добавляется без удаления старых текстов и администраторов.
        await db.execute(
            "CREATE TABLE IF NOT EXISTS photos "
            "(section TEXT PRIMARY KEY, file_id TEXT NOT NULL)"
        )
        await db.commit()


async def is_admin(user_id: int) -> bool:
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "SELECT 1 FROM admins WHERE user_id = ?", (user_id,)
        )
        return await cur.fetchone() is not None


async def add_admin(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT OR IGNORE INTO admins(user_id) VALUES (?)", (user_id,)
        )
        await db.commit()


async def list_admins():
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT user_id FROM admins ORDER BY user_id")
        return [row[0] for row in await cur.fetchall()]


async def get_text(section: str, default: str) -> str:
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "SELECT content FROM texts WHERE section = ?", (section,)
        )
        row = await cur.fetchone()
        return row[0] if row else default


async def set_text(section: str, content: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO texts(section, content) VALUES (?, ?) "
            "ON CONFLICT(section) DO UPDATE SET content = excluded.content",
            (section, content),
        )
        await db.commit()


async def get_photo(section: str):
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "SELECT file_id FROM photos WHERE section = ?", (section,)
        )
        row = await cur.fetchone()
        return row[0] if row else None


async def set_photo(section: str, file_id: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO photos(section, file_id) VALUES (?, ?) "
            "ON CONFLICT(section) DO UPDATE SET file_id = excluded.file_id",
            (section, file_id),
        )
        await db.commit()
