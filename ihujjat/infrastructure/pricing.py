"""Narx siyosati — bot va sayt uchun YAGONA joy (bot paketi o‘zgartirilmaydi).

* Har bir foydalanuvchiga dastlabki FREE_DOCUMENTS ta Word hujjat bepul, keyingisi PRICE Ucoin.
* Bot paketidagi `billing.FREE` (5) shu qiymatga almashtiriladi — bot ham, sayt ham bir xil hisoblaydi.
* Bazadagi `wallets.free_used <= 5` CHECK cheklovi limitni oshirishga to‘sqinlik qiladi, shuning uchun jadval bir marta,
  tranzaksiya ichida qayta quriladi (ma'lumot to‘liq ko‘chiriladi, cheklov `free_used >= 0` bo‘ladi; yuqori chegara kodda).
  Migratsiya idempotent: allaqachon bajarilgan bo‘lsa hech narsa qilmaydi.
"""
from __future__ import annotations

import sqlite3

FREE_DOCUMENTS = 100
PRICE = 1000

_WALLETS_DDL = ("CREATE TABLE wallets (user_id INTEGER PRIMARY KEY,balance INTEGER NOT NULL DEFAULT 0 CHECK(balance>=0),"
                "free_used INTEGER NOT NULL DEFAULT 0 CHECK(free_used>=0))")


def migrate_wallets(conn: sqlite3.Connection) -> bool:
    """`free_used<=5` cheklovini olib tashlaydi. True — migratsiya hozir bajarildi."""
    row = conn.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='wallets'").fetchone()
    if not row or "free_used<=5" not in row[0].replace(" ", ""):
        return False
    if conn.in_transaction:
        conn.commit()
    conn.execute("BEGIN IMMEDIATE")
    try:
        row = conn.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='wallets'").fetchone()
        if "free_used<=5" not in row[0].replace(" ", ""):        # boshqa jarayon ulgurdi
            conn.rollback()
            return False
        before = conn.execute("SELECT COUNT(*), COALESCE(SUM(balance),0), COALESCE(SUM(free_used),0) FROM wallets").fetchone()
        conn.execute("ALTER TABLE wallets RENAME TO wallets_pre_free_limit")
        conn.execute(_WALLETS_DDL)
        conn.execute("INSERT INTO wallets(user_id, balance, free_used) SELECT user_id, balance, free_used FROM wallets_pre_free_limit")
        after = conn.execute("SELECT COUNT(*), COALESCE(SUM(balance),0), COALESCE(SUM(free_used),0) FROM wallets").fetchone()
        if before != after:
            raise RuntimeError("wallets migratsiyasida ma'lumot mos kelmadi")
        conn.execute("DROP TABLE wallets_pre_free_limit")
        conn.commit()
        return True
    except BaseException:
        conn.rollback()
        raise


def install() -> None:
    """Jarayon uchun bir marta (veb: bootstrap, bot: run_local.py), BillingStore yaratilishidan OLDIN."""
    import billing
    billing.FREE = FREE_DOCUMENTS
    billing.PRICE = PRICE
    cls = billing.BillingStore
    if getattr(cls.__init__, "_ihujjat_pricing", False):
        return
    original_init = cls.__init__

    def __init__(self, connection, access):
        original_init(self, connection, access)
        migrate_wallets(self.db)

    __init__._ihujjat_pricing = True
    cls.__init__ = __init__
