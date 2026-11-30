"""Boshqaruv paneli use-case'lari (bot: 🛠 Admin paneli va 👑 Owner paneli).

Har bir amal oldidan huquq bot qoidalari bilan qayta tekshiriladi (UI ga ishonilmaydi):
owner — hammasi; admin — shablonlar va statistika; operator huquqlari (balans,
ommaviy xabar, maxsus kirishlar) owner tomonidan alohida beriladi.
"""
from __future__ import annotations

import base64
import binascii
import json
import re
import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable

from ..domain.errors import Conflict, DomainError, Forbidden, NotFound, ValidationFailed
from ..domain.models import User
from ..domain.ports import UnitOfWork
from ..infrastructure.pricing import FREE_DOCUMENTS

TZ = timezone(timedelta(hours=5))
SPECIAL_STATES = {"approved", "rejected", "revoked"}


def _int(value: object, field: str, message: str = "Telegram ID noto‘g‘ri.") -> int:
    text = str(value if value is not None else "").strip()
    if not text.isascii() or not text.isdigit() or not 0 < int(text) < 2 ** 63:
        raise ValidationFailed(message, {field: message})
    return int(text)


def _docx(payload: dict) -> bytes:
    raw = payload.get("docx")
    if not isinstance(raw, str) or not raw:
        raise ValidationFailed("Word faylini tanlang.", {"docx": "Fayl tanlanmagan."})
    try:
        data = base64.b64decode(raw.split(",", 1)[-1], validate=True)
    except (binascii.Error, ValueError):
        raise ValidationFailed("Faylni o‘qib bo‘lmadi.", {"docx": "Fayl buzilgan."}) from None
    return data


class AdminService:
    def __init__(self, uow: Callable[[], UnitOfWork], catalog, sample_path: Path, bot_username: Callable[[], str],
                 on_template_published: Callable[[], None] = lambda: None):
        self._uow, self._catalog, self._sample = uow, catalog, sample_path
        self._bot_username, self._published = bot_username, on_template_published

    # --- huquqlar ---
    def _p(self):
        return self._uow().platform

    def _perm(self, user: User, name: str) -> None:
        if not self._p().permissions(user.id).get(name):
            raise Forbidden({"owner": "Faqat owner uchun.", "admin": "Admin huquqi talab qilinadi.",
                             "credit": "Balans to‘ldirish huquqingiz yo‘q.",
                             "broadcast": "Ommaviy xabar yuborish huquqingiz yo‘q.",
                             "special": "Maxsus kirishlarni boshqarish huquqingiz yo‘q."}[name])

    def _any(self, user: User, *names: str) -> None:
        perms = self._p().permissions(user.id)
        if not any(perms.get(n) for n in names):
            raise Forbidden("Bu bo‘lim uchun huquqingiz yo‘q.")

    def can_upload(self, user: User) -> bool:
        """Katta so‘rov tanasini (DOCX shablon) o‘qishdan oldin — server qatlami chaqiradi."""
        return bool(self._p().permissions(user.id).get("admin"))

    # --- umumiy ko‘rinish ---
    def overview(self, user: User) -> dict:
        self._any(user, "admin")
        p = self._p()
        db = p.db
        one = lambda sql, *a: db.execute(sql, a).fetchone()[0]  # noqa: E731
        week = (datetime.now(TZ) - timedelta(days=7)).isoformat()
        tree = self._catalog.tree()
        stats = {
            "users": one("SELECT COUNT(*) FROM wallets WHERE user_id>0"),
            "companies": one("SELECT COUNT(*) FROM companies"),
            "profiles": one("SELECT COUNT(*) FROM personal_profiles"),
            "documents": one("SELECT COUNT(*) FROM generated_documents WHERE erased_at IS NULL"),
            "documents_week": one("SELECT COUNT(*) FROM generated_documents WHERE created_at>=?", week),
            "revenue": -one("SELECT COALESCE(SUM(amount),0) FROM wallet_ledger WHERE kind='paid_word'"),
            "topups": one("SELECT COALESCE(SUM(amount),0) FROM wallet_ledger WHERE kind='topup'"),
            "admins": len(p.accounts.admins()),
            "custom_templates": one("SELECT COUNT(*) FROM custom_templates"),
            "catalog_total": tree["total"],
            "web_sessions": _safe(db, "SELECT COUNT(DISTINCT user_id) FROM web_sessions WHERE expires_at>?",
                                  datetime.now(timezone.utc).timestamp()),
        }
        pending = {
            "special": _safe(db, "SELECT COUNT(*) FROM special_access WHERE state='pending'"),
            "privacy": _safe(db, "SELECT COUNT(*) FROM privacy_requests WHERE state='pending'"),
            "archive": _safe(db, "SELECT COUNT(*) FROM generated_documents WHERE archive_state!='archived' AND erased_at IS NULL"),
            "broadcast": _safe(db, "SELECT COUNT(*) FROM broadcast_recipients WHERE state='pending'"),
        }
        daily = db.execute("SELECT substr(created_at,1,10) d, COUNT(*) FROM generated_documents WHERE created_at>=? "
                           "GROUP BY d ORDER BY d", ((datetime.now(TZ) - timedelta(days=13)).isoformat(),)).fetchall()
        top = db.execute("SELECT title, COUNT(*) c FROM generated_documents GROUP BY template_id ORDER BY c DESC LIMIT 5").fetchall()
        return {"permissions": p.permissions(user.id), "stats": stats, "pending": pending,
                "daily": [{"date": d, "count": c} for d, c in daily],
                "top": [{"title": t, "count": c} for t, c in top],
                "channel": p.archive_store.channel(), "telegram": p.telegram.enabled, "bot": self._bot_username()}

    # --- foydalanuvchilar va balans (owner yoki balans operatori) ---
    def users(self, user: User, query: str = "", page: int = 1) -> dict:
        self._any(user, "owner", "credit")
        db = self._p().db
        names = _names(db)
        rows = db.execute(
            "SELECT w.user_id, w.balance, w.free_used, "
            "(SELECT COUNT(*) FROM generated_documents g WHERE g.owner=w.user_id AND g.erased_at IS NULL), "
            "(SELECT COUNT(*) FROM companies c WHERE c.owner=w.user_id), "
            "(SELECT MAX(created_at) FROM generated_documents g WHERE g.owner=w.user_id) "
            "FROM wallets w WHERE w.user_id>0 ORDER BY w.rowid DESC").fetchall()
        q = (query or "").strip().casefold()
        items = []
        for uid, balance, used, docs, companies, last in rows:
            name = names.get(uid, "")
            if q and q not in str(uid) and q not in name.casefold():
                continue
            items.append({"id": uid, "name": name, "balance": balance, "free_left": max(0, FREE_DOCUMENTS - used),
                          "documents": docs, "companies": companies, "last_document": last,
                          "role": self._p().role(uid)})
        page = max(1, page)
        size = 25
        return {"items": items[(page - 1) * size:page * size], "total": len(items), "page": page,
                "pages": max(1, -(-len(items) // size))}

    def credit(self, user: User, payload: dict) -> dict:
        self._perm(user, "credit")
        billing = self._p().billing
        target = _int(payload.get("user_id"), "user_id")
        amount = payload.get("amount")
        if not isinstance(amount, int) or isinstance(amount, bool) or not 0 < amount <= 10 ** 9:
            raise ValidationFailed("1–1 000 000 000 oralig‘ida butun summa kiriting.", {"amount": "Noto‘g‘ri summa."})
        note = str(payload.get("note") or "").strip()
        if not note or len(note) > 200 or any(ord(c) < 32 for c in note):
            raise ValidationFailed("To‘lov izohi 1–200 belgi bo‘lsin.", {"note": "1–200 belgi."})
        key = str(payload.get("key") or "")
        if not re.fullmatch(r"[A-Za-z0-9_-]{8,64}", key):
            key = secrets.token_hex(16)
        if not billing.has_wallet(target):
            raise NotFound("Foydalanuvchi topilmadi: u avval botda /start bosgan bo‘lishi kerak.")
        try:
            created = billing.credit(user.id, target, amount, note, "web_" + key)
        except PermissionError as error:
            raise Forbidden(str(error)) from None
        except ValueError as error:
            raise ValidationFailed(str(error)) from None
        summary = billing.summary(target)
        return {"created": created, "user_id": target, "balance": summary["balance"]}

    # --- shablonlar (admin) ---
    def templates(self, user: User) -> dict:
        self._perm(user, "admin")
        customs = self._p().customs.list()
        nodes = {n["id"]: n["path"] for n in self._catalog.leaf_nodes()}
        return {"items": [{"id": r["id"], "title": r["title"], "node": r["node"], "path": nodes.get(r["node"], r["node"]),
                           "fields": len(r["fields"]), "author": r["author"]} for r in reversed(customs)],
                "nodes": self._catalog.leaf_nodes()}

    def analyze_template(self, user: User, payload: dict) -> dict:
        self._perm(user, "admin")
        from custom_templates import analyze
        try:
            fields, body = analyze(_docx(payload))
        except ValueError as error:
            raise ValidationFailed(str(error), {"docx": str(error)}) from None
        return {"fields": [{"id": f["id"], "label": f["label"], "optional": f["optional"]} for f in fields],
                "excerpt": body[:1200]}

    def publish_template(self, user: User, payload: dict) -> dict:
        self._perm(user, "admin")
        title = str(payload.get("title") or "").strip()
        node = str(payload.get("node") or "")
        try:
            ident = self._p().customs.publish(user.id, self._p().accounts, node, title, _docx(payload), self._catalog.raw_nodes())
        except PermissionError as error:
            raise Forbidden(str(error)) from None
        except ValueError as error:
            raise ValidationFailed(str(error)) from None
        self._published()
        return {"id": ident, "url": f"/studio/{ident}"}

    def sample(self, user: User) -> tuple[bytes, str]:
        self._perm(user, "admin")
        if not self._sample.is_file():
            raise NotFound("Namuna topilmadi.")
        return self._sample.read_bytes(), self._sample.name

    # --- adminlar (owner) ---
    def admins(self, user: User) -> dict:
        self._perm(user, "owner")
        p = self._p()
        names = _names(p.db)
        return {"owner": {"id": p.accounts.owner_id(), "name": names.get(p.accounts.owner_id() or 0, "")},
                "items": [{"id": a, "name": names.get(a, ""), "credit": p.billing.is_operator(a),
                           "broadcast": p.broadcast.allowed(a), "special": p.special.operator(a)}
                          for a in p.accounts.admins()]}

    def add_admin(self, user: User, payload: dict) -> dict:
        self._perm(user, "owner")
        target = _int(payload.get("user_id"), "user_id")
        try:
            self._p().accounts.add_admin(user.id, target)
        except PermissionError as error:
            raise Forbidden(str(error)) from None
        except ValueError as error:
            raise ValidationFailed(str(error), {"user_id": str(error)}) from None
        return self.admins(user)

    def remove_admin(self, user: User, target: str) -> dict:
        self._perm(user, "owner")
        ident = _int(target, "user_id")
        if ident not in self._p().accounts.admins():
            raise NotFound("Admin topilmadi.")
        self._p().accounts.remove_admin(user.id, ident)
        return self.admins(user)

    def set_permissions(self, user: User, target: str, payload: dict) -> dict:
        self._perm(user, "owner")
        p = self._p()
        ident = _int(target, "user_id")
        if ident not in p.accounts.admins():
            raise NotFound("Avval foydalanuvchini admin sifatida qo‘shing.")
        try:
            if "credit" in payload:
                p.billing.grant(user.id, ident, bool(payload["credit"]))
            if "broadcast" in payload:
                p.broadcast.grant(user.id, ident, bool(payload["broadcast"]))
            if "special" in payload:
                p.special.grant_operator(user.id, ident, bool(payload["special"]))
        except PermissionError:
            raise Forbidden("Faqat owner uchun.") from None
        except ValueError as error:
            raise ValidationFailed(str(error)) from None
        return self.admins(user)

    # --- ommaviy xabar (owner yoki ruxsat berilgan admin) ---
    def broadcasts(self, user: User) -> dict:
        self._perm(user, "broadcast")
        db = self._p().db
        jobs = db.execute("SELECT rowid, id, actor, text FROM broadcasts ORDER BY rowid DESC LIMIT 10").fetchall()
        items = []
        for _rowid, job, actor, text in jobs:
            counts = dict(db.execute("SELECT state, COUNT(*) FROM broadcast_recipients WHERE job=? GROUP BY state", (job,)))
            items.append({"id": job, "actor": actor, "text": text, "counts": counts, "total": sum(counts.values())})
        recipients = db.execute("SELECT COUNT(*) FROM wallets WHERE user_id>0").fetchone()[0]
        return {"items": items, "recipients": recipients}

    def create_broadcast(self, user: User, payload: dict) -> dict:
        self._perm(user, "broadcast")
        text = str(payload.get("text") or "").strip()
        if not text or len(text) > 4000 or text.startswith("/"):
            raise ValidationFailed("1–4000 belgili matn yozing.", {"text": "1–4000 belgi, «/» bilan boshlanmasin."})
        key = str(payload.get("key") or "")
        if not re.fullmatch(r"[A-Za-z0-9]{16,64}", key):
            raise ValidationFailed("Sahifani yangilab, qayta urinib ko‘ring.")
        db = self._p().db
        users = [r[0] for r in db.execute("SELECT user_id FROM wallets WHERE user_id>0")]
        # Bot bilan bir xil: qat'iy nusxa + nonce — takroriy bosish zararsiz. Yuborishni bot jarayoni bajaradi.
        with db:
            db.execute("INSERT OR IGNORE INTO broadcasts VALUES (?,?,?)", ("web" + key, user.id, text))
            db.executemany("INSERT OR IGNORE INTO broadcast_recipients VALUES (?,?,'pending')",
                           [("web" + key, u) for u in users])
        return {"id": "web" + key, "recipients": len(users), **self.broadcasts(user)}

    # --- maxsus kirishlar (owner yoki maxsus operator) ---
    def special_access(self, user: User) -> dict:
        self._perm(user, "special")
        db = self._p().db
        names = _names(db)
        rows = db.execute("SELECT user_id, state FROM special_access ORDER BY CASE state WHEN 'pending' THEN 0 "
                          "WHEN 'approved' THEN 1 ELSE 2 END, user_id").fetchall()
        return {"items": [{"id": u, "state": s, "name": names.get(u, "")} for u, s in rows]}

    def decide_special(self, user: User, target: str, payload: dict) -> dict:
        self._perm(user, "special")
        ident = _int(target, "user_id")
        state = payload.get("state")
        if state not in SPECIAL_STATES:
            raise ValidationFailed("Holatni tanlang.", {"state": "approved, rejected yoki revoked."})
        try:
            self._p().special.decide(user.id, ident, state)
        except PermissionError as error:
            raise Forbidden(str(error)) from None
        return self.special_access(user)

    def grant_special(self, user: User, payload: dict) -> dict:
        """ID bo‘yicha to‘g‘ridan-to‘g‘ri ruxsat berish (so‘rov kutmasdan)."""
        return self.decide_special(user, str(payload.get("user_id", "")), {"state": "approved"})

    # --- arxiv kanali (owner) ---
    def archive(self, user: User) -> dict:
        self._perm(user, "owner")
        p = self._p()
        queue = p.db.execute("SELECT seq, document_id, archive_state, title, created_at FROM generated_documents "
                             "WHERE archive_state!='archived' AND erased_at IS NULL ORDER BY seq DESC LIMIT 50").fetchall()
        archived = p.db.execute("SELECT COUNT(*) FROM generated_documents WHERE archive_state='archived'").fetchone()[0]
        return {"channel": p.archive_store.channel(), "telegram": p.telegram.enabled, "archived": archived,
                "queue": [dict(seq=r[0], document_id=r[1], state=r[2], title=r[3], created_at=r[4]) for r in queue]}

    def _check_channel(self, target: object) -> dict:
        p = self._p()
        if not p.telegram.enabled:
            raise DomainError("Telegram bot sozlanmagan.")
        value = str(target or "").strip()
        if re.fullmatch(r"-?\d{5,20}", value):
            chat: object = int(value)
        elif re.fullmatch(r"@?[A-Za-z][A-Za-z0-9_]{3,31}", value):
            chat = value if value.startswith("@") else "@" + value
        else:
            raise ValidationFailed("Kanal ID (-100…) yoki @username kiriting.", {"target": "Noto‘g‘ri qiymat."})
        from types import SimpleNamespace

        from archive import ArchiveFlow
        try:
            # Botdagi tekshiruv: kanal turi, bot adminligi va xabar joylash huquqi.
            return ArchiveFlow.check_channel(SimpleNamespace(bot=p), chat)
        except Exception:
            raise ValidationFailed("Kanal topilmadi yoki botda xabar joylash huquqi yo‘q. Botni kanalga admin qiling.",
                                   {"target": "Huquq yo‘q."}) from None

    def check_channel(self, user: User, payload: dict) -> dict:
        self._perm(user, "owner")
        return {"channel": self._check_channel(payload.get("target"))}

    def bind_channel(self, user: User, payload: dict) -> dict:
        self._perm(user, "owner")
        channel = self._check_channel(payload.get("target"))
        p = self._p()
        p.archive_store.bind_channel(user.id, p.accounts, channel["id"], channel["title"])
        # Kanal ulanmaganda yaratilgan hujjatlar "unconfigured" — endi navbatga o‘tkaziladi.
        with p.db:
            p.db.execute("UPDATE generated_documents SET archive_state='pending' WHERE archive_state='unconfigured'")
        return self.archive(user)

    def retry_archive(self, user: User, seq: str) -> dict:
        self._perm(user, "owner")
        p = self._p()
        if not str(seq).isdigit():
            raise NotFound("Hujjat topilmadi.")
        row = p.archive_store.row(int(seq))
        if not row:
            raise NotFound("Hujjat topilmadi.")
        if not p.archive_store.channel():
            raise Conflict("Avval arxiv kanalini ulang.")
        row = p.archiver.archive_one(row, force=True)
        return {"seq": row["seq"], "state": row["archive_state"], **self.archive(user)}

    # --- maxfiylik murojaatlari (owner) ---
    def privacy_requests(self, user: User) -> dict:
        self._perm(user, "owner")
        db = self._p().db
        names = _names(db)
        rows = db.execute("SELECT id, owner, kind, created_at, state FROM privacy_requests "
                          "ORDER BY CASE state WHEN 'pending' THEN 0 ELSE 1 END, created_at DESC LIMIT 100").fetchall()
        return {"items": [dict(id=r[0], user_id=r[1], name=names.get(r[1], ""), kind=r[2], created_at=r[3], state=r[4])
                          for r in rows]}

    def resolve_privacy(self, user: User, ident: str, payload: dict) -> dict:
        self._perm(user, "owner")
        state = payload.get("state", "done")
        if state not in {"done", "rejected", "pending"}:
            raise ValidationFailed("Holat noto‘g‘ri.")
        db = self._p().db
        with db:
            changed = db.execute("UPDATE privacy_requests SET state=? WHERE id=?", (state, str(ident))).rowcount
        if not changed:
            raise NotFound("Murojaat topilmadi.")
        return self.privacy_requests(user)


def _safe(db, sql: str, *args) -> int:
    try:
        return db.execute(sql, args).fetchone()[0] or 0
    except Exception:
        return 0


def _names(db) -> dict[int, str]:
    """Ko‘rsatish uchun ism: profil ismi, bo‘lmasa Telegram'dagi ism (veb kirishdan)."""
    names: dict[int, str] = {}
    for table in ("web_logins", "web_sessions"):
        try:
            for uid, name in db.execute(f"SELECT user_id, name FROM {table} WHERE user_id IS NOT NULL AND name!='' "
                                        f"ORDER BY created_at"):
                names[int(uid)] = name
        except Exception:
            pass
    try:
        for uid, data in db.execute("SELECT user_id, data FROM personal_profiles"):
            name = (json.loads(data) or {}).get("name")
            if name:
                names[int(uid)] = name
    except Exception:
        pass
    return names
