"""Hisob use-case'lari: profil, firmalar, arxiv, hamyon, huquqiy matnlar."""
from __future__ import annotations

import secrets
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Mapping

from ..domain.errors import ConsentRequired, DomainError, NotFound, PaymentRequired, ValidationFailed
from ..domain.models import User
from ..domain.ports import RequisiteParser, UnitOfWork

def _utc() -> str:
    return datetime.now(timezone.utc).isoformat()


TOPUP_AMOUNTS = (5000, 10000, 25000, 50000, 100000)
LEGAL_FILES = {"terms": "Foydalanish-shartlari.md", "privacy": "Maxfiylik-siyosati.md"}


class AccountService:
    def __init__(self, uow: Callable[[], UnitOfWork], requisites: RequisiteParser, legal_dir: Path,
                 demo_topup: bool, bot_username: Callable[[], str] = lambda: "", delivery=None,
                 enforce_consent: bool = True):
        self._uow, self._parser = uow, requisites
        self._legal_dir, self._demo_topup, self._bot_username = legal_dir, demo_topup, bot_username
        self._delivery, self._enforce_consent = delivery, enforce_consent

    def _consent(self, owner: int) -> None:
        if self._enforce_consent and not self._uow().platform.privacy.valid(owner):
            raise ConsentRequired("Maxfiylik roziligi qaytarib olingan. Davom etish uchun botda /start bosib, "
                                  "shartlarga qayta rozilik bering.")

    def _can_topup(self, user: User) -> bool:
        # Test to‘ldirish faqat egasi uchun: ommaviy saytda boshqalar "bepul pul" ololmaydi.
        return self._demo_topup and user.is_owner

    # --- profil ---
    def me(self, user: User) -> dict:
        uow = self._uow()
        docs = uow.archive.list(user.id)
        platform = uow.platform
        profile = platform.accounts.profile(user.id)
        return {**user.to_dict(), "guest": False, "wallet": uow.wallet.summary(user.id).to_dict(),
                "companies_count": len(uow.companies.list(user.id)), "documents_count": len(docs),
                "recent": [d.to_dict() for d in docs[:5]], "demo_topup": self._can_topup(user),
                "bot": self._bot_username(), "role": platform.role(user.id),
                "permissions": platform.permissions(user.id), "consent": platform.privacy.valid(user.id),
                "special": platform.special.allowed(user.id), "display_name": profile.get("name") or user.name,
                "support": platform.privacy.config.get("contact", "")}

    # --- shaxsiy profil (bot: 👤 Profil) ---
    def profile(self, user: User) -> dict:
        platform = self._uow().platform
        return {"telegram_id": user.id, "role": platform.role(user.id),
                "profile": platform.accounts.profile(user.id), "telegram_name": user.name}

    def save_profile(self, user: User, payload: object) -> dict:
        from accounts import PERSONAL, validate_personal
        if not isinstance(payload, Mapping):
            raise DomainError("Profil ma'lumotlari obyekt bo‘lishi kerak.")
        self._consent(user.id)
        clean, errors = {}, {}
        for key, _label in PERSONAL:
            value = str(payload.get(key) or "").strip()
            if not value:
                clean[key] = ""
                continue
            try:
                clean[key] = validate_personal(key, value)
            except ValueError as error:
                errors[key] = str(error)
        if errors:
            raise ValidationFailed("Profilda xato bor.", errors)
        self._uow().platform.accounts.save_profile(user.id, {k: v or "-" for k, v in clean.items()})
        return self.profile(user)

    # --- maxfiylik (bot: /mydata, /delete_data, /withdraw) ---
    def privacy(self, user: User) -> dict:
        platform = self._uow().platform
        privacy, db = platform.privacy, platform.db
        counts = {}
        for name, column in (("companies", "owner"), ("generated_documents", "owner"), ("personal_profiles", "user_id")):
            try:
                counts[name] = db.execute(f"SELECT COUNT(*) FROM {name} WHERE {column}=?", (user.id,)).fetchone()[0]
            except Exception:
                counts[name] = 0
        consent = db.execute("SELECT accepted_at, withdrawn_at, version FROM privacy_consents WHERE user_id=?",
                             (user.id,)).fetchone()
        requests = db.execute("SELECT id, kind, created_at, state FROM privacy_requests WHERE owner=? "
                              "ORDER BY created_at DESC LIMIT 20", (user.id,)).fetchall()
        return {"enabled": privacy.enabled(), "valid": privacy.valid(user.id), "version": privacy.version,
                "accepted_at": consent[0] if consent else None, "withdrawn_at": consent[1] if consent else None,
                "contact": privacy.config.get("contact", ""), "operator": privacy.config.get("operator_name", ""),
                "retention_days": privacy.config.get("retention_days", 90), "counts": counts,
                "requests": [dict(id=r[0], kind=r[1], created_at=r[2], state=r[3]) for r in requests],
                "bot": self._bot_username()}

    def privacy_request(self, user: User, kind: object) -> dict:
        if kind not in {"delete", "withdraw"}:
            raise ValidationFailed("Murojaat turini tanlang.", {"kind": "delete yoki withdraw."})
        platform = self._uow().platform
        privacy = platform.privacy
        if not privacy.enabled():
            raise DomainError("Maxfiylik moduli o‘chirilgan.")
        db = platform.db
        # Privacy.withdraw bilan bir xil yozuvlar (bot suhbat sessiyalari vebda yo‘q).
        with db:
            db.execute("UPDATE privacy_consents SET withdrawn_at=? WHERE user_id=?", (_utc(), user.id))
            db.execute("INSERT INTO privacy_events(owner,action,digest,created_at) VALUES (?,?,?,?)",
                       (user.id, "withdraw", privacy.digest, _utc()))
            try:
                db.execute("UPDATE mini_requests SET state='failed',payload='{}',result='Rozilik qaytarib olingan.' "
                           "WHERE owner=? AND state IN ('draft','queued')", (user.id,))
            except Exception:
                pass
        ident = privacy.request(user.id, kind)
        return {"request_id": ident, "contact": privacy.config.get("contact", ""), **self.privacy(user)}

    # --- maxsus bo‘lim (bot: 🔐 Maxsus bo‘lim) ---
    def special(self, user: User) -> dict:
        platform = self._uow().platform
        allowed = platform.special.allowed(user.id)
        row = platform.db.execute("SELECT state FROM special_access WHERE user_id=?", (user.id,)).fetchone()
        count = platform.db.execute("SELECT COUNT(*) FROM generated_documents WHERE owner=? AND template_id LIKE 'sp\\_%' ESCAPE '\\'",
                                    (user.id,)).fetchone()[0]
        from ..infrastructure.templates import SpecialTemplate
        templates = [{"id": f"sp_{k}", "title": title, "kind": "Doimiy" if k == "r" else "Bir martalik"}
                     for k, title in SpecialTemplate.KINDS.items()] if allowed else []
        return {"allowed": allowed, "state": "approved" if allowed else (row[0] if row else "none"),
                "documents": count, "templates": templates}

    def special_request(self, user: User) -> dict:
        self._consent(user.id)
        platform = self._uow().platform
        if not platform.special.allowed(user.id):
            row = platform.db.execute("SELECT state FROM special_access WHERE user_id=?", (user.id,)).fetchone()
            if not row or row[0] != "pending":
                with platform.db:
                    platform.db.execute("INSERT OR REPLACE INTO special_access VALUES (?,'pending')", (user.id,))
        return self.special(user)

    # --- hujjatni Telegram chatga yuborish ---
    def send_to_telegram(self, owner: int, seq: int) -> dict:
        if self._delivery is None:
            raise DomainError("Telegram bot sozlanmagan.")
        self._require_paid(owner, seq)
        return self._delivery.send_to_chat(self._uow(), owner, seq)

    # --- to‘lov holati (hujjat to‘lovsiz berilmaydi) ---
    def _document_key(self, owner: int, seq: int) -> str:
        row = self._uow().archive.raw(owner, seq)
        if not row:
            raise NotFound("Hujjat topilmadi yoki o‘chirilgan.")
        return row["request_key"]

    def _require_paid(self, owner: int, seq: int) -> None:
        key = self._document_key(owner, seq)
        if self._uow().wallet.payment_state(owner, key, seq) == "unsettled":
            raise PaymentRequired("Bu hujjat uchun to‘lov hali hisobdan o‘tmagan. «To‘lash» tugmasini bosing.")

    def pay_document(self, owner: int, seq: int) -> dict:
        """To‘lanmagan hujjat uchun bir martalik to‘lov (bepul limit, Ucoin yoki maxsus). Takroriy chaqiruv — bepul."""
        self._consent(owner)
        key = self._document_key(owner, seq)
        uow = self._uow()
        uow.wallet.charge_existing(owner, key, seq)
        return {"paid": True, "wallet": uow.wallet.summary(owner).to_dict()}

    # --- firmalar ---
    def companies(self, owner: int) -> list[dict]:
        return self._uow().companies.list(owner)

    def save_company(self, owner: int, payload: object, company_id: str | None = None) -> dict:
        if not isinstance(payload, Mapping):
            raise DomainError("Firma ma'lumotlari obyekt bo‘lishi kerak.")
        self._consent(owner)
        repo = self._uow().companies
        ident = repo.save(owner, {k: str(v) for k, v in payload.items() if v is not None}, company_id)
        return repo.get(owner, ident) or {"id": ident}

    def delete_company(self, owner: int, company_id: str) -> None:
        self._uow().companies.delete(owner, company_id)

    def parse_requisites(self, text: str) -> dict:
        company, warnings = self._parser.parse(text)
        return {"company": company, "warnings": warnings}

    # --- arxiv ---
    def archive(self, owner: int) -> list[dict]:
        return [d.to_dict() for d in self._uow().archive.list(owner)]

    def archive_detail(self, owner: int, seq: int) -> dict:
        detail = self._uow().archive.detail(owner, seq)
        if not detail:
            raise NotFound("Hujjat topilmadi.")
        return detail

    def archive_file(self, owner: int, seq: int) -> tuple[bytes, str]:
        self._require_paid(owner, seq)
        found = self._uow().archive.file(owner, seq)
        if not found:
            raise NotFound("Hujjat topilmadi yoki o‘chirilgan.")
        return found

    # --- hamyon ---
    def wallet(self, user: User) -> dict:
        uow = self._uow()
        return {"wallet": uow.wallet.summary(user.id).to_dict(), "ledger": uow.wallet.ledger(user.id)[:100],
                "amounts": list(TOPUP_AMOUNTS), "demo_topup": self._can_topup(user), "bot": self._bot_username()}

    def topup(self, user: User, amount: object) -> dict:
        if not self._can_topup(user):
            raise DomainError("Hisobni to‘ldirish Telegram bot orqali: botda «💳 Hisobim» bo‘limini oching.")
        owner = user.id
        if not isinstance(amount, int) or isinstance(amount, bool) or amount not in TOPUP_AMOUNTS:
            raise ValidationFailed("Summani ro‘yxatdan tanlang.", {"amount": "Noto‘g‘ri summa."})
        uow = self._uow()
        uow.wallet.credit(owner, amount, "Veb test rejimi", "web_" + secrets.token_hex(8))
        return {"message": f"{amount:,} Ucoin hisobga qo‘shildi".replace(",", " "),
                "wallet": uow.wallet.summary(owner).to_dict()}

    # --- huquqiy matnlar ---
    def legal(self, kind: str) -> dict:
        if kind not in LEGAL_FILES:
            raise NotFound("Hujjat topilmadi.")
        privacy = self._uow().platform.privacy
        if privacy.enabled():
            # Botdagi rozilik aynan shu versiyalangan matnga beriladi — sayt ham shuni ko‘rsatadi.
            return {"kind": kind, "text": privacy.document(kind), "version": privacy.version}
        name = LEGAL_FILES.get(kind)
        path = self._legal_dir / name if name else None
        if not path or not path.is_file():
            raise NotFound("Hujjat topilmadi.")
        return {"kind": kind, "text": path.read_text(encoding="utf-8")}
