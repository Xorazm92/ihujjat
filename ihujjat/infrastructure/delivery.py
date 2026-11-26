"""Hujjatni Telegramga yetkazish: arxiv kanali va foydalanuvchi chati.

Veb Word faylni darhol brauzerga beradi; Telegram nusxalari ishonchli navbat (`outbox`) orqali fonda yuboriladi —
tarmoq uzilsa qayta uriniladi, takror yuborilmaydi. Foydalanuvchi bosgan «Telegramga yuborish» tugmasi sinxron.
"""
from __future__ import annotations

import json
import logging
from typing import Callable

from ..domain.errors import DomainError, NotFound
from . import outbox
from .telegram import TelegramError

log = logging.getLogger("ihujjat.delivery")


def _definitely_rejected(error: TelegramError) -> bool:
    """Telegram so‘rovni aniq rad etdi (4xx, 429 emas) — boshqa usul bilan urinish takror yaratmaydi."""
    return error.code is not None and 400 <= error.code < 500 and error.code != 429


def send_document_to_chat(uow, owner: int, seq: int) -> None:
    """Hujjatni egasining chatiga yuborish. Xatoda `TelegramError` (outbox uni tasniflaydi).

    Muqobil usullar (kanal nusxasi → file_id → fayl yuklash) faqat oldingisi ANIQ rad etilganda sinanadi;
    noma'lum natijada (timeout) to‘xtaydi — aks holda bitta hujjat ikki marta borishi mumkin edi.
    """
    platform = uow.platform
    store = platform.archive_store
    row = store.row(seq, owner)
    if not row:
        raise LookupError(seq)
    caption = platform.archiver.caption(row)
    if row["archive_state"] == "archived" and row["message_id"] and row["channel_id"]:
        try:
            platform.api("copyMessage", chat_id=owner, from_chat_id=row["channel_id"],
                         message_id=row["message_id"], caption=caption)
            return
        except TelegramError as error:
            if not _definitely_rejected(error):
                raise
    if row["file_id"]:
        try:
            platform.api("sendDocument", chat_id=owner, document=row["file_id"], caption=caption)
            return
        except TelegramError as error:
            if not _definitely_rejected(error):
                raise
    response = platform.send_document(owner, row["docx"], row["filename"], caption=caption)
    file_id = (response or {}).get("document", {}).get("file_id")
    if file_id:
        store.update(seq, file_id=file_id)


class TelegramDelivery:
    def __init__(self, uow_factory: Callable[[], object], worker: "outbox.OutboxWorker | None" = None):
        self._new_uow = uow_factory
        self.worker = worker

    # --- fonda (outbox) ---
    def schedule(self, owner: int, seq: int, to_chat: bool, conn=None) -> None:
        """Arxiv kanaliga nusxa va (xohlasa) chatga hujjat — navbatga; takroriy chaqiruv yangi vazifa yaratmaydi."""
        own = conn is None
        conn = conn if conn is not None else self._new_uow().connection
        try:
            outbox.enqueue(conn, "archive", f"archive:{seq}", None, {"seq": seq})
            if to_chat:
                outbox.enqueue(conn, "chat_document", f"chatdoc:{seq}", owner, {"seq": seq})
        finally:
            if own:
                conn.close()
        if self.worker is not None:
            self.worker.wake()

    # --- sinxron (foydalanuvchi tugmasi) ---
    def send_to_chat(self, uow, owner: int, seq: int) -> dict:
        if not uow.platform.telegram.enabled:
            raise DomainError("Telegram bot sozlanmagan.")
        try:
            send_document_to_chat(uow, owner, seq)
        except LookupError:
            raise NotFound("Hujjat topilmadi.") from None
        except TelegramError as error:
            if error.code == 403:
                raise DomainError("Bot sizga xabar yubora olmayapti. Telegramda botni oching va /start bosing.") from None
            if error.maybe_sent:
                raise DomainError("Telegram javobi kelmadi — hujjat yetib borgan bo‘lishi mumkin. Avval chatni tekshiring.") from None
            raise DomainError("Telegramga yuborib bo‘lmadi. Birozdan keyin qayta urinib ko‘ring.") from None
        return {"sent": True}


def firm_snapshot(company: dict | None, role: str, raw_fields: list[dict], answers: dict) -> dict:
    """Arxiv yozuvi uchun firma ma'lumoti — bot `ArchiveService.finish` bilan bir xil shakl."""
    from companies import mappings
    company = company or {}
    firm = {key: company.get(key, "") for key in ("id", "name", "stir")}
    firm["role"] = role
    try:
        firm["parties"] = {group["title"]: answers[ident] for group in mappings(raw_fields).values()
                           for ident, key in group["fields"].items() if key == "name" and answers.get(ident)}
    except Exception:
        firm["parties"] = {}
    json.dumps(firm, ensure_ascii=False)
    return firm
