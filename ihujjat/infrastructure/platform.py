"""Bot platformasi xizmatlari ustidan yagona adapter (Facade).

Bot va veb bitta bazada ishlaydi. Huquqlar (owner/admin/operatorlar), maxsus bo‘lim,
ommaviy xabar, admin shablonlari, arxiv kanali va maxfiylik qoidalari bot kodida —
bu yerda ular bir ulanish (thread) uchun yig‘iladi va veb uchun ochiladi.
Bot obyektini to‘liq yaratish shart emas: bot klasslari faqat `companies.db`,
`accounts`, `billing`, `api`, `send_document` atributlariga tayanadi.
"""
from __future__ import annotations

import json
import sqlite3
from functools import cached_property
from pathlib import Path
from types import SimpleNamespace

from .telegram import TelegramGateway


class LegacyPlatform:
    def __init__(self, conn: sqlite3.Connection, telegram: TelegramGateway, runtime_dir: Path | None = None):
        self.db = conn
        self.telegram = telegram
        self.runtime_dir = runtime_dir
        # Bot klasslari kutadigan minimal "bot" interfeysi:
        self.companies = SimpleNamespace(db=conn)

    # --- Telegram (ArchiveService, Special.send uchun) ---
    def api(self, method: str, **payload):
        return self.telegram.api(method, **payload)

    def send_document(self, chat_id, data, filename, caption=None):
        return self.telegram.send_document(chat_id, data, filename, caption)

    # --- bot store'lari (dangasa yaratiladi) ---
    @cached_property
    def accounts(self):
        from accounts import AccountStore
        return AccountStore(self.db)

    @cached_property
    def billing(self):
        from billing import BillingStore
        store = BillingStore(self.db, self.accounts)
        store.special_allowed = lambda user: self.special.allowed(user)
        return store

    @cached_property
    def special(self):
        from special import Special
        return Special(self)

    @cached_property
    def broadcast(self):
        from broadcast import BroadcastFlow
        return BroadcastFlow(self)

    @cached_property
    def customs(self):
        from custom_templates import CustomStore
        return CustomStore(self.db)

    @cached_property
    def archive_store(self):
        from archive import ArchiveStore
        return ArchiveStore(self.db)

    @cached_property
    def archiver(self):
        from archive import ArchiveService
        return ArchiveService(self, self.archive_store)

    def privacy_config(self) -> dict | None:
        """Maxfiylik sozlamasi aynan shu saytning runtime papkasidan (global muhit o‘zgaruvchisidan emas)."""
        if self.runtime_dir is None:
            return None              # bot klassining o‘z qoidasi (BOT_RUNTIME_DIR)
        path = self.runtime_dir / "privacy-config.json"
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"enabled": False}

    @cached_property
    def privacy(self):
        from privacy import Privacy
        return Privacy(self, self.privacy_config())

    # --- yordamchilar ---
    def role(self, user_id: int) -> str:
        if self.accounts.is_owner(user_id):
            return "owner"
        if self.accounts.is_admin(user_id):
            return "admin"
        return "user"

    def permissions(self, user_id: int) -> dict:
        is_admin = self.accounts.is_admin(user_id)
        return {
            "owner": self.accounts.is_owner(user_id),
            "admin": is_admin,
            "credit": self.billing.is_operator(user_id),
            "broadcast": is_admin and self.broadcast.allowed(user_id),
            "special": is_admin and self.special.operator(user_id),
        }
