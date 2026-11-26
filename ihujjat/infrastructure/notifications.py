"""Foydalanuvchiga Telegram bildirishnomalari — bot va sayt uchun YAGONA joy.

Ilgaklar bot paketidagi store klasslariga (BillingStore.credit, Special.decide) o‘rnatiladi,
shuning uchun amal qayerdan bajarilmasin (bot paneli yoki sayt paneli) — xabar bir xil
va bir marta yuboriladi:
  * hisob to‘ldirildi — faqat yangi yozuv bo‘lsa (takroriy idempotent kalit xabar bermaydi);
  * maxsus bo‘lim ruxsati — faqat holat haqiqatan o‘zgarganda.
Yuborish ishonchli navbat (outbox) orqali: qayta urinish, takror yo‘q, xato holati bazada qayd etiladi.
"""
from __future__ import annotations

import logging

from . import outbox

log = logging.getLogger("ihujjat.notify")
_state: dict = {"worker": None}

SPECIAL_TEXT = {
    "approved": "🔐 Maxsus bo‘limga kirish ruxsati berildi.\n\nShartnomalar bepul: botda «🔐 Maxsus bo‘lim» yoki saytdagi «Maxsus bo‘lim» sahifasi.",
    "rejected": "🔐 Maxsus bo‘limga kirish so‘rovingiz rad etildi.",
    "revoked": "🔐 Maxsus bo‘limga kirish ruxsati bekor qilindi.",
}


def _fmt(n: int) -> str:
    return f"{n:,}".replace(",", " ")


def credit_text(amount: int, balance: int) -> str:
    return f"💳 Hisobingiz to‘ldirildi: +{_fmt(amount)} Ucoin\nJoriy balans: {_fmt(balance)} Ucoin"


def notify(conn, user_id: int, text: str, dedup_key: str) -> bool:
    """Bildirishnomani ishonchli navbatga qo‘yish (outbox). Bir xil kalit — bitta xabar."""
    created = outbox.enqueue(conn, "message", dedup_key, user_id, {"text": text})
    worker = _state.get("worker")
    if worker is not None:
        worker.wake()
    return created


def install(token: str = "", worker=None) -> None:
    """Jarayon uchun bir marta: bot va veb jarayonlari ikkalasi chaqiradi. Yuborishni `worker` (outbox) bajaradi."""
    _state["worker"] = worker
    import billing
    import special

    if not getattr(billing.BillingStore.credit, "_ihujjat_notify", False):
        original_credit = billing.BillingStore.credit

        def credit(self, actor, user, amount, note, key):
            created = original_credit(self, actor, user, amount, note, key)
            if created:   # takroriy idempotent kalit (created=False) — xabar yo‘q
                notify(self.db, user, credit_text(amount, self.summary(user)["balance"]), f"credit:{key}")
            return created
        credit._ihujjat_notify = True
        billing.BillingStore.credit = credit

    if not getattr(special.Special.decide, "_ihujjat_notify", False):
        original_decide = special.Special.decide

        def decide(self, actor, target, state):
            row = self.db.execute("SELECT state FROM special_access WHERE user_id=?", (target,)).fetchone()
            previous = row[0] if row else None
            original_decide(self, actor, target, state)
            if state != previous and state in SPECIAL_TEXT:
                audit = self.db.execute("SELECT MAX(seq) FROM special_audit WHERE target=?", (target,)).fetchone()[0]
                notify(self.db, target, SPECIAL_TEXT[state], f"special:{target}:{state}:{audit}")
        decide._ihujjat_notify = True
        special.Special.decide = decide
