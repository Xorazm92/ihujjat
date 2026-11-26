"""Domen xatolari. HTTP qatlami ularni status kodlariga o‘giradi."""
from __future__ import annotations


class DomainError(Exception):
    status = 400
    code = "bad_request"

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message

    def to_dict(self) -> dict:
        return {"ok": False, "error": self.message, "code": self.code}


class NotFound(DomainError):
    status = 404
    code = "not_found"


class ValidationFailed(DomainError):
    """Bir yoki bir nechta maydon xatosi: {field_id: xabar}."""

    status = 422
    code = "validation_failed"

    def __init__(self, message: str, fields: dict[str, str] | None = None):
        super().__init__(message)
        self.fields = fields or {}

    def to_dict(self) -> dict:
        return {**super().to_dict(), "fields": self.fields}


class PaymentRequired(DomainError):
    status = 402
    code = "payment_required"


class Conflict(DomainError):
    status = 409
    code = "conflict"


class Unauthorized(DomainError):
    """Amal uchun Telegram orqali kirish kerak."""

    status = 401
    code = "auth_required"


class Forbidden(DomainError):
    status = 403
    code = "forbidden"


class ConsentRequired(Forbidden):
    """Maxfiylik roziligi qaytarib olingan: yangi ma'lumotga ishlov berilmaydi."""

    code = "consent_required"


class TooManyRequests(DomainError):
    status = 429
    code = "rate_limited"
