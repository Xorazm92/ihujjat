"""SQLite: har bir oqim (thread) uchun alohida ulanish va repozitoriylar to‘plami."""
from __future__ import annotations

import sqlite3
import threading
from pathlib import Path
from typing import Callable, Generic, TypeVar

T = TypeVar("T")


def connect(path: Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), timeout=30, check_same_thread=True)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA busy_timeout=30000")
    return conn


def ensure_schema(path: Path) -> None:
    """Bot bilan umumiy baza. Faqat veb uchun zarur jadvallar yo‘q bo‘lsa yaratiladi."""
    with connect(path) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS access_settings (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
        conn.execute("CREATE TABLE IF NOT EXISTS companies (id TEXT PRIMARY KEY, owner INTEGER NOT NULL, data TEXT NOT NULL)")


def release_stale_web_holds(path: Path) -> int:
    """Veb-server qayta ishga tushganda yakunlanmay qolgan veb-rezervlarni bo‘shatadi.

    Eski server Word yaratishda xato bo‘lsa rezervni qaytarmas edi — natijada bepul
    limit "band" bo‘lib qolardi. Bot rezervlari (boshqa kalitlar) tegilmaydi.
    """
    with connect(path) as conn:
        exists = conn.execute("SELECT 1 FROM sqlite_master WHERE name='billing_reservations'").fetchone()
        if not exists:
            return 0
        from .billing_guard import WEB_KEY_SQL
        # oddiy (`web_…`) VA maxsus (`special:web_…`) veb rezervlari — ilgari maxsuslari tushib qolardi
        return conn.execute(f"UPDATE billing_reservations SET state='released' WHERE state='held' AND {WEB_KEY_SQL}").rowcount


class ThreadScoped(Generic[T]):
    """Har bir oqim uchun bir marta yaratiladigan obyekt (masalan, UnitOfWork)."""

    def __init__(self, factory: Callable[[], T]):
        self._factory = factory
        self._local = threading.local()

    def get(self) -> T:
        value = getattr(self._local, "value", None)
        if value is None:
            value = self._factory()
            self._local.value = value
        return value
