"""SQLite repozitoriylari — bot paketidagi Store klasslari ustidan adapterlar.

Bot va veb bitta bazadan foydalanadi, shuning uchun sxema va biznes qoidalari
(billing rezervi, hujjat raqamlash) bot kodida qoladi; bu yerda faqat
port kontraktiga moslashtiriladi va xatolar domen xatolariga o‘giriladi.
"""
from __future__ import annotations

import json
import sqlite3
from typing import Mapping

from ..domain.errors import Forbidden, NotFound, PaymentRequired, ValidationFailed
from ..domain.models import ArchivedDocument, Wallet


class LocalOwnerAccess:
    """Veb-ilova bitta egaga tegishli: u owner va operator hisoblanadi."""

    def is_owner(self, user) -> bool:
        return True

    def is_admin(self, user) -> bool:
        return True


class SqliteCompanyRepository:
    def __init__(self, conn: sqlite3.Connection):
        import companies as legacy  # bot paketi
        self._legacy = legacy
        store = legacy.CompanyStore.__new__(legacy.CompanyStore)
        store.db = conn
        self._store = store

    def list(self, owner: int) -> list[dict]:
        return self._store.list(owner)

    def get(self, owner: int, company_id: str) -> dict | None:
        return self._store.get(owner, company_id)

    def save(self, owner: int, data: Mapping[str, str], company_id: str | None = None) -> str:
        errors: dict[str, str] = {}
        for key, _label, optional in self._legacy.FIELDS:
            value = str(data.get(key) or "").strip() or ("-" if optional else "")
            try:
                self._legacy.validate(key, value)
            except ValueError as error:
                errors[key] = "Majburiy maydon." if not value else str(error)
        if errors:
            raise ValidationFailed("Firma ma'lumotlarida xato bor.", errors)
        try:
            return self._store.save(owner, dict(data), company_id)
        except ValueError as error:
            raise NotFound(str(error)) from None

    def delete(self, owner: int, company_id: str) -> None:
        if not self._store.get(owner, company_id):
            raise NotFound("Firma topilmadi.")
        self._store.delete(owner, company_id)


class SqliteWalletRepository:
    def __init__(self, conn: sqlite3.Connection, platform=None):
        import billing as legacy
        self._legacy = legacy
        # Rezerv va hisob — haqiqiy huquqlar bilan (maxsus bo‘lim ruxsati shu yerda tekshiriladi).
        self._store = platform.billing if platform is not None else legacy.BillingStore(conn, LocalOwnerAccess())
        # Test to‘ldirish (faqat egasi uchun, AccountService tekshiradi) — operator tekshiruvisiz.
        self._demo = legacy.BillingStore(conn, LocalOwnerAccess())

    def summary(self, owner: int) -> Wallet:
        data = self._store.summary(owner)
        return Wallet(balance=data["balance"], free_left=max(0, data["free_left"] - data["held_free"]),
                      available=data["available"], price=self._legacy.PRICE, free_total=self._legacy.FREE)

    def reserve(self, owner: int, key: str) -> str:
        try:
            return self._store.reserve(owner, key)["kind"]
        except self._legacy.InsufficientFunds as error:
            raise PaymentRequired(str(error)) from None
        except PermissionError as error:
            raise Forbidden(str(error)) from None

    def release(self, owner: int, key: str) -> None:
        self._store.release(owner, key)

    def settle(self, owner: int, key: str, document_seq: int) -> None:
        """Settle; agar rezerv boshqa jarayon tomonidan bo‘shatilgan bo‘lsa (masalan, eski bot qayta ishga tushdi) —
        qayta rezerv qilib, bir marta settle qiladi. Ikki marta yechish mumkin emas: settle idempotent."""
        try:
            self._store.settle(owner, key, document_seq)
        except ValueError:
            prior = self._store.reservation(owner, key)
            if not prior or prior["state"] != "released":
                raise
            self.reserve(owner, key)                 # PaymentRequired → hujjat to‘lovsiz (qulf) qoladi
            self._store.settle(owner, key, document_seq)

    def _ledger_has(self, owner: int, document_seq: int) -> bool:
        """Hisob daftarida shu hujjat uchun yozuv bor-yo‘qligi (`doc:<seq>` — bot settle bilan bir xil kalit)."""
        return self._store.db.execute("SELECT 1 FROM wallet_ledger WHERE entry_key=? AND owner=?",
                                      (f"doc:{document_seq}", owner)).fetchone() is not None

    def payment_state(self, owner: int, key: str, document_seq: int) -> str:
        """'settled' — to‘langan (yoki bepul/maxsus hisobdan o‘tgan); 'unsettled' — hujjat bor, to‘lov yo‘q;
        'none' — rezerv yozuvi yo‘q (billingdan oldingi eski yozuvlar).

        Hisob daftaridagi `doc:<seq>` yozuvi — to‘lov dalili: rezerv holati qanday bo‘lmasin, qayta yechilmaydi.
        """
        if self._ledger_has(owner, document_seq):
            return "settled"
        prior = self._store.reservation(owner, key)
        if prior is None:
            return "none"
        return "settled" if prior["state"] == "settled" and prior["document_seq"] == document_seq else "unsettled"

    def charge_existing(self, owner: int, key: str, document_seq: int) -> None:
        """Mavjud, lekin to‘lanmagan hujjat uchun to‘lov (botdagi «yuklash» bilan bir xil qoida). Idempotent."""
        if self._ledger_has(owner, document_seq):
            # Allaqachon yechilgan: faqat rezerv holatini moslashtiramiz (ikkinchi yechim va 500 xato bo‘lmaydi).
            with self._store.db:
                self._store.db.execute("UPDATE billing_reservations SET state='settled', document_seq=? "
                                       "WHERE owner=? AND request_key=? AND state!='settled'", (document_seq, owner, key))
            return
        if self.payment_state(owner, key, document_seq) == "settled":
            return
        self.reserve(owner, key)
        try:
            self._store.settle(owner, key, document_seq)
        except BaseException:
            self._store.release(owner, key)
            raise

    def credit(self, owner: int, amount: int, note: str, key: str) -> None:
        try:
            self._demo.credit(owner, owner, amount, note, key)
        except ValueError as error:
            raise ValidationFailed(str(error), {"amount": str(error)}) from None

    def ledger(self, owner: int) -> list[dict]:
        return [{k: v for k, v in row.items() if k != "actor"} for row in self._store.ledger(owner)]


class SqliteArchiveRepository:
    _COLUMNS = ("seq,document_id,title,template_id,filename,created_at,archive_state,file_id,"
                "CASE WHEN EXISTS (SELECT 1 FROM wallet_ledger l WHERE l.owner=generated_documents.owner "
                "AND l.entry_key='doc:'||generated_documents.seq) THEN 'settled' ELSE "
                "(SELECT r.state FROM billing_reservations r WHERE r.owner=generated_documents.owner "
                "AND r.request_key=generated_documents.request_key) END AS payment")

    def __init__(self, conn: sqlite3.Connection):
        import archive as legacy
        self._db = conn
        self._store = legacy.ArchiveStore(conn)

    @staticmethod
    def _model(row: Mapping) -> ArchivedDocument:
        return ArchivedDocument(seq=row["seq"], document_id=row["document_id"], title=row["title"],
                                template_id=str(row["template_id"]), filename=row["filename"],
                                created_at=row["created_at"], archived=row.get("archive_state") == "archived",
                                paid=row.get("payment", "settled") in (None, "settled"))

    def raw(self, owner: int, seq: int) -> dict | None:
        return self._store.row(seq, owner)

    def create(self, owner, key, title, template_id, filename, docx, answers, firm) -> ArchivedDocument:
        row = self._store.create(owner=owner, request_key=key, title=title, template_id=template_id,
                                 filename=filename, docx=docx, answers=dict(answers), firm=dict(firm))
        return self._model(row)

    def list(self, owner: int) -> list[ArchivedDocument]:
        cursor = self._db.execute(
            f"SELECT {self._COLUMNS} FROM generated_documents WHERE owner=? AND erased_at IS NULL ORDER BY seq DESC",
            (owner,))
        names = [c[0] for c in cursor.description]
        return [self._model(dict(zip(names, row))) for row in cursor]

    def detail(self, owner: int, seq: int) -> dict | None:
        row = self._store.row(seq, owner)
        if not row:
            return None
        return {**self._model(row).to_dict(),
                "answers": json.loads(row.get("answers") or "{}"),
                "firm": json.loads(row.get("firm") or "{}")}

    def file(self, owner: int, seq: int) -> tuple[bytes, str] | None:
        row = self._store.row(seq, owner)
        return (row["docx"], row["filename"]) if row else None


class SqliteUnitOfWork:
    """Bitta oqim uchun: bitta ulanish, repozitoriylar va bot platformasi xizmatlari."""

    def __init__(self, conn: sqlite3.Connection, telegram=None, runtime_dir=None):
        from .platform import LegacyPlatform
        from .telegram import TelegramGateway
        self.connection = conn
        self.platform = LegacyPlatform(conn, telegram or TelegramGateway(""), runtime_dir)
        self.companies = SqliteCompanyRepository(conn)
        self.wallet = SqliteWalletRepository(conn, self.platform)
        self.archive = SqliteArchiveRepository(conn)
