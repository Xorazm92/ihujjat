"""Telegram orqali kirish uchun SQLite saqlovchi (bot va veb bitta bazada).

Oqim: sayt nonce yaratadi → foydalanuvchi t.me/<bot>?start=weblogin_<nonce> ni bosadi →
bot nonce'ni foydalanuvchi ID'si bilan tasdiqlaydi → sayt so‘rovni oladi va sessiya ochadi.
Sessiya tokeni bazada faqat SHA-256 xeshi ko‘rinishida saqlanadi.
"""
from __future__ import annotations

import sqlite3
import time

SCHEMA = """
CREATE TABLE IF NOT EXISTS web_logins (
    nonce TEXT PRIMARY KEY, created_at REAL NOT NULL, expires_at REAL NOT NULL,
    user_id INTEGER, name TEXT NOT NULL DEFAULT '', confirmed_at REAL,
    code TEXT NOT NULL DEFAULT '', agent TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS web_sessions (
    token_hash TEXT PRIMARY KEY, user_id INTEGER NOT NULL, name TEXT NOT NULL,
    created_at REAL NOT NULL, expires_at REAL NOT NULL);
CREATE INDEX IF NOT EXISTS web_sessions_user ON web_sessions(user_id);
"""


def ensure_auth_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)
    columns = {row[1] for row in conn.execute("PRAGMA table_info(web_logins)")}
    for column in ("code", "agent"):
        if column not in columns:
            conn.execute(f"ALTER TABLE web_logins ADD COLUMN {column} TEXT NOT NULL DEFAULT ''")
    conn.commit()


def login_info(conn: sqlite3.Connection, nonce: str) -> tuple[str, str] | None:
    """Bot uchun: (tasdiqlash kodi, brauzer tavsifi) — faqat faol va tasdiqlanmagan so‘rov uchun."""
    ensure_auth_schema(conn)
    row = conn.execute("SELECT code, agent FROM web_logins WHERE nonce=? AND user_id IS NULL AND expires_at > ?",
                       (nonce, time.time())).fetchone()
    return (row[0], row[1]) if row else None


class SqliteAuthRepository:
    def __init__(self, conn: sqlite3.Connection):
        self._db = conn
        ensure_auth_schema(conn)

    def create_login(self, nonce: str, ttl: int, code: str = "", agent: str = "") -> None:
        now = time.time()
        with self._db:
            self._db.execute("DELETE FROM web_logins WHERE expires_at < ?", (now - 3600,))
            self._db.execute("INSERT INTO web_logins(nonce, created_at, expires_at, code, agent) VALUES (?,?,?,?,?)",
                             (nonce, now, now + ttl, code, agent[:160]))

    def confirm_login(self, nonce: str, user_id: int, name: str) -> bool:
        return confirm_login(self._db, nonce, user_id, name)

    def take_login(self, nonce: str) -> tuple[str, int | None, str] | None:
        """(holat, user_id, ism): holat = pending | confirmed | expired. Tasdiqlangan nonce bir marta ishlatiladi."""
        row = self._db.execute("SELECT expires_at, user_id, name FROM web_logins WHERE nonce=?", (nonce,)).fetchone()
        if not row:
            return None
        expires_at, user_id, name = row
        if user_id is not None:
            with self._db:
                self._db.execute("DELETE FROM web_logins WHERE nonce=?", (nonce,))
            return "confirmed", user_id, name
        return ("expired" if expires_at < time.time() else "pending"), None, ""

    def create_session(self, token_hash: str, user_id: int, name: str, ttl: int) -> None:
        now = time.time()
        with self._db:
            self._db.execute("DELETE FROM web_sessions WHERE expires_at < ?", (now,))
            self._db.execute("INSERT INTO web_sessions VALUES (?,?,?,?,?)", (token_hash, user_id, name, now, now + ttl))

    def session(self, token_hash: str) -> tuple[int, str] | None:
        row = self._db.execute("SELECT user_id, name FROM web_sessions WHERE token_hash=? AND expires_at > ?",
                               (token_hash, time.time())).fetchone()
        return (row[0], row[1]) if row else None

    def delete_session(self, token_hash: str) -> None:
        with self._db:
            self._db.execute("DELETE FROM web_sessions WHERE token_hash=?", (token_hash,))

    def owner_id(self) -> int | None:
        row = self._db.execute("SELECT value FROM access_settings WHERE key='owner_id'").fetchone()
        try:
            return int(row[0]) if row else None
        except (TypeError, ValueError):
            return None


def confirm_login(conn: sqlite3.Connection, nonce: str, user_id: int, name: str) -> bool:
    """Bot tomonidan chaqiriladi. Muddati o‘tmagan va hali tasdiqlanmagan nonce'ni bog‘laydi."""
    ensure_auth_schema(conn)
    with conn:
        cur = conn.execute("UPDATE web_logins SET user_id=?, name=?, confirmed_at=? "
                           "WHERE nonce=? AND user_id IS NULL AND expires_at > ?",
                           (user_id, name[:120], time.time(), nonce, time.time()))
    return cur.rowcount == 1


def adopt_legacy_owner_data(conn: sqlite3.Connection, legacy_id: int, owner_id: int) -> int:
    """Eski bitta-foydalanuvchili veb-hisobdagi firmalar va hujjatlarni egaga bir marta o‘tkazadi.

    Test Ucoin balansi o‘tkazilmaydi (u haqiqiy to‘lov emas edi).
    """
    if legacy_id == owner_id:
        return 0
    flag = conn.execute("SELECT value FROM access_settings WHERE key='web_legacy_adopted'").fetchone()
    if flag:
        return 0
    with conn:
        moved = conn.execute("UPDATE companies SET owner=? WHERE owner=?", (owner_id, legacy_id)).rowcount
        has_docs = conn.execute("SELECT 1 FROM sqlite_master WHERE name='generated_documents'").fetchone()
        if has_docs:
            moved += conn.execute("UPDATE generated_documents SET owner=? WHERE owner=?", (owner_id, legacy_id)).rowcount
        conn.execute("INSERT OR REPLACE INTO access_settings VALUES ('web_legacy_adopted', ?)", (str(owner_id),))
    return moved
