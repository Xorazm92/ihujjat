"""To‘lov rezervlarini tiklash chegarasi: har jarayon FAQAT o‘z yarim qolgan rezervlarini bo‘shatadi.

Audit topilmasi (M1): bot ishga tushganda `BillingStore.recover_pending()` BARCHA `held` rezervlarni bo‘shatardi —
jumladan, ayni paytda saytda Word yaratilayotgan rezervni ham. Natija: settle muvaffaqiyatsiz, foydalanuvchi xato
ko‘radi, hujjat esa arxivda to‘lovsiz qolardi.

* Bot jarayoni (run_local.py) `install_scoped_recovery()` ni chaqiradi: bot faqat o‘zining (veb bo‘lmagan) rezervlarini
  bo‘shatadi.
* Veb jarayoni ishga tushganda `database.release_stale_web_holds()` FAQAT veb rezervlarini (oddiy va maxsus) bo‘shatadi —
  shu paytda veb'da yarim qolgan so‘rov bo‘lishi mumkin emas (jarayon endi ishga tushdi).
"""
from __future__ import annotations

# `web_…` — oddiy, `special:web_…` — maxsus bo‘lim (veb). LIKE'da `_` — escape qilinadi.
WEB_KEY_SQL = "(request_key LIKE 'web\\_%' ESCAPE '\\' OR request_key LIKE 'special:web\\_%' ESCAPE '\\')"


def is_web_key(key: str) -> bool:
    return key.startswith("web_") or key.startswith("special:web_")


def install_scoped_recovery() -> None:
    import billing

    if getattr(billing.BillingStore.recover_pending, "_ihujjat_scoped", False):
        return

    def recover_pending(self):
        # Bot kodi bilan bir xil, lekin veb rezervlari (boshqa jarayon) tegilmaydi.
        with self.db:
            self.db.execute(f"UPDATE billing_reservations SET state='released' WHERE state='held' AND NOT {WEB_KEY_SQL}")

    recover_pending._ihujjat_scoped = True
    billing.BillingStore.recover_pending = recover_pending
