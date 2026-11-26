"""Hujjat studiyasi use-case'lari: tavsif, jonli ko‘rinish, tekshiruv, avtoto‘ldirish, Word yaratish."""
from __future__ import annotations

import re
import secrets
from typing import Callable, Mapping

from ..domain.errors import ConsentRequired, DomainError, Forbidden, NotFound, Unauthorized, ValidationFailed
from ..domain.ports import RequisiteParser, TemplateRepository, UnitOfWork


def _answers(payload: object) -> dict[str, str]:
    if not isinstance(payload, Mapping):
        raise DomainError("answers obyekt bo‘lishi kerak.")
    clean = {}
    for key, value in payload.items():
        if value is None:
            continue
        text = str(value)
        if len(text) > 2000:
            raise ValidationFailed("Qiymat juda uzun.", {str(key): "2000 belgidan oshmasin."})
        clean[str(key)] = text
    return clean


class StudioService:
    def __init__(self, templates: TemplateRepository, uow: Callable[[], UnitOfWork],
                 requisites: RequisiteParser, delivery=None, enforce_consent: bool = True):
        self._templates, self._uow, self._parser = templates, uow, requisites
        self._delivery, self._enforce_consent = delivery, enforce_consent

    # --- kirish nazorati ---
    def _template(self, doc_id: str, owner: int | None):
        """Maxsus bo‘lim shablonlari faqat ruxsat berilganlarga ko‘rinadi."""
        if str(doc_id).startswith("sp_"):
            if owner is None:
                raise Unauthorized("Maxsus bo‘lim uchun Telegram orqali kiring.")
            if not self._uow().platform.special.allowed(owner):
                raise Forbidden("Maxsus bo‘limga kirish ruxsati kerak. «Maxsus bo‘lim» sahifasidan so‘rov yuboring.")
        return self._templates.get(doc_id)

    def require_consent(self, owner: int) -> None:
        if self._enforce_consent and not self._uow().platform.privacy.valid(owner):
            raise ConsentRequired("Maxfiylik roziligi qaytarib olingan. Davom etish uchun botda /start bosib, "
                                  "shartlarga qayta rozilik bering.")

    def describe(self, doc_id: str, owner: int | None = None) -> dict:
        return self._template(doc_id, owner).describe().to_dict()

    def preview(self, doc_id: str, payload: object, owner: int | None = None, issuer: str = "") -> dict:
        template = self._template(doc_id, owner)
        answers = _answers(payload)
        html = template.preview_html(answers, issuer) if _is_special(template) else template.preview_html(answers)
        return {"html": html, "progress": template.progress(answers).to_dict(), "errors": template.check(answers)}

    def validate(self, doc_id: str, payload: object, owner: int | None = None) -> dict:
        template = self._template(doc_id, owner)
        answers = _answers(payload)
        return {"errors": template.check(answers), "progress": template.progress(answers).to_dict()}

    def autofill(self, doc_id: str, role: str, company_id: str = "", text: str = "", owner: int | None = None) -> dict:
        template = self._template(doc_id, owner)
        roles = {r.id for r in template.describe().roles}
        if role not in roles:
            raise ValidationFailed("Hujjatdagi tarafni tanlang.", {"role": "Taraf tanlanmagan."})
        warnings: list[str] = []
        if company_id:
            if owner is None:
                raise Unauthorized("Saqlangan firmalardan foydalanish uchun Telegram orqali kiring.")
            company = self._uow().companies.get(owner, company_id)
            if not company:
                raise NotFound("Firma topilmadi.")
        elif text.strip():
            company, warnings = self._parser.parse(text)
        else:
            raise ValidationFailed("Firma tanlang yoki rekvizitlar matnini joylang.", {"text": "Bo‘sh."})
        answers = template.autofill(company, role)
        return {"answers": answers, "filled": len(answers), "warnings": warnings}

    def generate(self, owner: int, doc_id: str, payload: object, request_key: str = "",
                 company_id: str = "", role: str = "", issuer: str = "", send_telegram: bool = False) -> dict:
        from ..infrastructure.delivery import firm_snapshot
        template = self._template(doc_id, owner)
        self.require_consent(owner)
        answers = _answers(payload)
        errors = template.check(answers)
        special = _is_special(template)
        if special and str(issuer) not in template.issuer_ids():
            errors["issuer"] = "Ijrochi firmani tanlang."
        if errors:
            raise ValidationFailed(f"{len(errors)} ta maydonni tekshiring.", errors)
        key = request_key if re.fullmatch(r"[A-Za-z0-9_-]{8,64}", request_key or "") else secrets.token_hex(8)
        key = f"web_{doc_id}_{key}"
        if special:
            key = "special:" + key        # bot qoidasi: maxsus bo‘lim hujjatlari bepul
        uow = self._uow()
        company = uow.companies.get(owner, company_id) if company_id else None
        # Holat mashinasi: reserve → render → archive (owner+key bo‘yicha idempotent) → settle.
        # * render/archive xatosi → rezerv qaytariladi, hujjat yozuvi yo‘q.
        # * archive'dan keyin rezerv HECH QACHON qaytarilmaydi: settle bo‘shatilgan rezervni qayta oladi; pul yetmasa
        #   hujjat "to‘lanmagan" (qulf) holatda qoladi va yuklashdan oldin to‘lanadi — bepul hujjat paydo bo‘lmaydi.
        # * takroriy so‘rov (bir xil kalit) → o‘sha hujjat, bitta to‘lov (settle idempotent).
        kind = uow.wallet.reserve(owner, key)   # bepul limit, 1000 Ucoin yoki maxsus (bepul)
        try:
            if special:
                docx, filename = template.render_for(uow.platform.special, owner, key, issuer, answers)
            else:
                docx, filename = template.render_docx(answers)
            descriptor = template.describe()
            firm = firm_snapshot(company, role, getattr(template, "_raw_fields", []), answers)
            archived = uow.archive.create(owner, key, descriptor.title, doc_id if not special else f"{doc_id}_{issuer}",
                                          filename, docx, answers, firm)
        except PermissionError as error:
            uow.wallet.release(owner, key)
            raise Forbidden(str(error)) from None
        except ValueError as error:
            uow.wallet.release(owner, key)   # xato bo‘lsa rezerv qaytariladi
            raise ValidationFailed(str(error)) from None
        except BaseException:
            uow.wallet.release(owner, key)
            raise
        uow.wallet.settle(owner, key, archived.seq)   # PaymentRequired → hujjat qulf, rezerv yo‘q
        if self._delivery is not None:
            self._delivery.schedule(owner, archived.seq, bool(send_telegram), uow.connection)
        return {"document": archived.to_dict(), "download_url": f"/api/archive/{archived.seq}/download",
                "wallet": uow.wallet.summary(owner).to_dict(), "charge": kind,
                "telegram": bool(send_telegram and self._delivery is not None)}


def _is_special(template) -> bool:
    return hasattr(template, "render_for")
