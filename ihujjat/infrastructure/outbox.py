"""Ishonchli Telegram yetkazish navbati (outbox): bildirishnomalar, arxiv kanali nusxalari, chatga hujjat.

Audit topilmasi (M2): yetkazish "yubor va unut" edi — bitta tarmoq xatosi xabarni butunlay yo‘qotardi.

Kafolatlar:
* **Takror yo‘q**: har vazifaning noyob `dedup_key` i bor (navbatga bir marta qo‘yiladi); `sent` bo‘lgach qayta yuborilmaydi.
* **Qayta urinish**: aniq yetmagan xatolarda (ulanib bo‘lmadi, DNS, 5xx, 429) — eksponensial kutish, `MAX_ATTEMPTS` gacha.
* **Doimiy xato** (4xx: bot bloklangan, chat yo‘q) → `dead`, qayta urinilmaydi.
* **Noma'lum natija** (timeout/uzilish — Telegram bajargan bo‘lishi mumkin) → `unknown`, avtomatik qayta YUBORILMAYDI
  (takroriy xabar bo‘lmasin); jarayon yiqilganda `sending` → `unknown` (xuddi shu sabab).
* Bot va veb jarayonlari bir vaqtda ishlashi xavfsiz: vazifa atomar `UPDATE … WHERE state IN (…)` bilan olinadi.
* Token yo‘q (test/dev) → hech narsa yuborilmaydi, vazifalar `pending` holatida kutadi (urinish sanalmaydi).
"""
from __future__ import annotations

import json
import logging
import sqlite3
import threading
import time
from typing import Callable

from .telegram import TelegramError

log = logging.getLogger("ihujjat.outbox")

MAX_ATTEMPTS = 8
BASE_DELAY = 30.0         # 30, 60, 120, … soniya
MAX_DELAY = 3600.0

SCHEMA = """CREATE TABLE IF NOT EXISTS web_outbox (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    dedup_key TEXT NOT NULL UNIQUE,
    kind TEXT NOT NULL,
    chat_id INTEGER,
    payload TEXT NOT NULL DEFAULT '{}',
    state TEXT NOT NULL DEFAULT 'pending',
    attempts INTEGER NOT NULL DEFAULT 0,
    next_attempt_at REAL NOT NULL DEFAULT 0,
    last_error TEXT NOT NULL DEFAULT '',
    created_at REAL NOT NULL,
    updated_at REAL NOT NULL)"""
INDEX = "CREATE INDEX IF NOT EXISTS web_outbox_due ON web_outbox(state, next_attempt_at)"


def ensure(conn: sqlite3.Connection) -> None:
    conn.execute(SCHEMA)
    conn.execute(INDEX)


def enqueue(conn: sqlite3.Connection, kind: str, dedup_key: str, chat_id: int | None = None,
            payload: dict | None = None, now: float | None = None) -> bool:
    """Navbatga qo‘yish. Bir xil `dedup_key` ikkinchi marta qo‘shilmaydi (False)."""
    ensure(conn)
    now = time.time() if now is None else now
    with conn:
        cur = conn.execute(
            "INSERT OR IGNORE INTO web_outbox(dedup_key,kind,chat_id,payload,created_at,updated_at) VALUES (?,?,?,?,?,?)",
            (dedup_key, kind, chat_id, json.dumps(payload or {}, ensure_ascii=False), now, now))
    return cur.rowcount == 1


def stats(conn: sqlite3.Connection) -> dict[str, int]:
    try:
        return dict(conn.execute("SELECT state, COUNT(*) FROM web_outbox GROUP BY state").fetchall())
    except sqlite3.OperationalError:
        return {}


def classify(error: TelegramError) -> tuple[str, str, float | None]:
    """(yangi holat, xato turi, kutish soniyasi yoki None — standart backoff)."""
    code = error.code
    if code == 429:
        return "failed", "http-429", float(error.retry_after or BASE_DELAY)
    if code is not None and 400 <= code < 500:
        return "dead", f"http-{code}", None
    if code is not None:
        return "failed", f"http-{code}", None
    if error.maybe_sent:
        return "unknown", "ambiguous", None
    return "failed", "network", None


class OutboxWorker:
    def __init__(self, uow_factory: Callable[[], object], clock: Callable[[], float] = time.time,
                 max_attempts: int = MAX_ATTEMPTS):
        self._new_uow = uow_factory
        self._clock = clock
        self._max_attempts = max_attempts
        self._wake = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self, interval: float = 15.0) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._thread = threading.Thread(target=self._loop, args=(interval,), name="tg-outbox", daemon=True)
        self._thread.start()

    def wake(self) -> None:
        self._wake.set()

    def _loop(self, interval: float) -> None:
        try:
            self.recover()
        except Exception as error:  # noqa: BLE001
            log.warning("Outbox tiklanmadi: %s", type(error).__name__)
        while True:
            try:
                self.process_once()
            except Exception as error:  # noqa: BLE001 — fon ishchisi to‘xtamasin
                log.warning("Outbox xatosi: %s", type(error).__name__)
            self._wake.wait(interval)
            self._wake.clear()

    def recover(self) -> int:
        """Yiqilgan jarayondan qolgan `sending` → `unknown` (yuborilgan bo‘lishi mumkin — qayta yuborilmaydi)."""
        conn = self._new_uow().connection
        ensure(conn)
        with conn:
            return conn.execute("UPDATE web_outbox SET state='unknown', last_error='interrupted', updated_at=? "
                                "WHERE state='sending'", (self._clock(),)).rowcount

    def process_once(self, limit: int = 20) -> dict[str, int]:
        uow = self._new_uow()
        conn = uow.connection
        ensure(conn)
        result: dict[str, int] = {}
        if not uow.platform.telegram.enabled:
            return result
        now = self._clock()
        due = conn.execute("SELECT id FROM web_outbox WHERE state IN ('pending','failed') AND next_attempt_at<=? "
                           "ORDER BY id LIMIT ?", (now, limit)).fetchall()
        for (job_id,) in due:
            with conn:
                claimed = conn.execute("UPDATE web_outbox SET state='sending', updated_at=? "
                                       "WHERE id=? AND state IN ('pending','failed')", (now, job_id)).rowcount
            if not claimed:
                continue
            kind, chat_id, payload, attempts = conn.execute(
                "SELECT kind, chat_id, payload, attempts FROM web_outbox WHERE id=?", (job_id,)).fetchone()
            state, error, delay = self._deliver(uow, kind, chat_id, json.loads(payload or "{}"))
            attempts += 1
            if state == "failed" and attempts >= self._max_attempts:
                state = "dead"
            wait = delay if delay is not None else min(MAX_DELAY, BASE_DELAY * 2 ** (attempts - 1))
            with conn:
                conn.execute("UPDATE web_outbox SET state=?, attempts=?, next_attempt_at=?, last_error=?, updated_at=? "
                             "WHERE id=?", (state, attempts, now + wait, error, self._clock(), job_id))
            result[state] = result.get(state, 0) + 1
        return result

    def _deliver(self, uow, kind: str, chat_id: int | None, payload: dict) -> tuple[str, str, float | None]:
        try:
            if kind == "message":
                uow.platform.api("sendMessage", chat_id=chat_id, text=payload["text"])
                return "sent", "", None
            if kind == "archive":
                return self._archive(uow, int(payload["seq"]))
            if kind == "chat_document":
                from .delivery import send_document_to_chat
                send_document_to_chat(uow, int(chat_id), int(payload["seq"]))
                return "sent", "", None
            return "dead", "unknown-kind", None
        except TelegramError as error:
            return classify(error)
        except LookupError:
            return "dead", "document-missing", None

    @staticmethod
    def _archive(uow, seq: int) -> tuple[str, str, float | None]:
        """Bot `ArchiveService.archive_one` bilan bir xil holatlar; farqi — aniq yetmagan xatoda qayta urinish mumkin."""
        platform = uow.platform
        store = platform.archive_store
        row = store.row(seq)
        if row is None:
            raise LookupError(seq)
        if row["archive_state"] == "archived":
            return "sent", "", None
        if row["archive_state"] in ("uploading", "unknown"):
            return "unknown", "ambiguous", None             # owner panelda ogohlantirish bilan qo‘lda qayta yuklaydi
        channel = store.channel()
        if not channel:
            return "skipped", "no-channel", None
        store.update(seq, archive_state="uploading", channel_id=channel["id"])
        try:
            response = platform.send_document(channel["id"], row["docx"], row["filename"],
                                              caption=platform.archiver.caption(row))
        except TelegramError as error:
            state, kind, delay = classify(error)
            store.update(seq, archive_state={"failed": "pending", "dead": "failed"}.get(state, "unknown"))
            return state, kind, delay
        store.update(seq, archive_state="archived", message_id=response["message_id"],
                     file_id=response["document"]["file_id"])
        return "sent", "", None
