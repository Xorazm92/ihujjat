"""Telegram Bot API gateway (veb-server tomonidan: arxiv kanali, hujjatni chatga yuborish).

Polling faqat bot jarayonida. Veb faqat chiqish so‘rovlarini yuboradi. Token hech qachon
logga yoki xato matniga tushmaydi: xatolar `TelegramError` ga, URL'siz o‘giriladi.
"""
from __future__ import annotations

import errno
import json
import secrets
import socket
import urllib.error
import urllib.request


NOT_SENT_ERRNOS = {errno.ECONNREFUSED, errno.ENETUNREACH, errno.EHOSTUNREACH, errno.EADDRNOTAVAIL}


class TelegramError(RuntimeError):
    """Telegram so‘rovi bajarilmadi.

    `code` — HTTP status (bo‘lsa). `maybe_sent` — so‘rov Telegram'ga yetib, bajarilgan bo‘lishi MUMKINmi:
    False — aniq yetmagan (ulanib bo‘lmadi, DNS) → xavfsiz qayta urinish; True — noma'lum (timeout, uzilish) →
    avtomatik qayta yuborilmaydi (takroriy xabar bo‘lmasin).
    """

    def __init__(self, message: str, code: int | None = None, maybe_sent: bool = False, retry_after: int | None = None):
        super().__init__(message)
        self.code = code
        self.maybe_sent = maybe_sent
        self.retry_after = retry_after


class TelegramHTTPError(TelegramError, urllib.error.HTTPError):
    """HTTP xatosi. Bot kodi (ArchiveService) 4xx ni `urllib.error.HTTPError` sifatida tekshiradi."""

    def __init__(self, description: str, code: int, retry_after: int | None = None):
        TelegramError.__init__(self, description, code, maybe_sent=False, retry_after=retry_after)
        urllib.error.HTTPError.__init__(self, "https://api.telegram.org/", code, description, None, None)

    def __str__(self) -> str:
        return str(self.args[0]) if self.args else "Telegram xatosi"


class TelegramGateway:
    def __init__(self, token: str, timeout: int = 40, api_base: str = "https://api.telegram.org"):
        self._base = f"{api_base.rstrip('/')}/bot{token}/" if token else ""
        self._timeout = timeout

    @property
    def enabled(self) -> bool:
        return bool(self._base)

    def _open(self, request: urllib.request.Request, timeout: int) -> dict:
        if not self._base:
            raise TelegramError("Telegram bot sozlanmagan.")
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                result = json.load(response)
        except urllib.error.HTTPError as error:
            description, retry_after = "", None
            try:
                data = json.loads(error.read() or b"{}")
                description = data.get("description", "")
                retry_after = (data.get("parameters") or {}).get("retry_after")
            except (ValueError, OSError):
                pass
            # HTTPError ichida token bor URL saqlanadi — uni tashqariga chiqarmaymiz.
            raise TelegramHTTPError(description or f"Telegram HTTP {error.code}", error.code, retry_after) from None
        except urllib.error.URLError as error:
            # Ulanish o‘rnatilmagan (refused, DNS, tarmoq yo‘q) — so‘rov aniq yetmagan.
            reason = error.reason
            not_sent = isinstance(reason, (ConnectionRefusedError, socket.gaierror)) or (
                isinstance(reason, OSError) and getattr(reason, "errno", None) in NOT_SENT_ERRNOS)
            raise TelegramError("Telegram bilan aloqa yo‘q.", maybe_sent=not not_sent) from None
        except (TimeoutError, OSError):
            # Javob kutilayotganda uzildi — Telegram so‘rovni bajargan bo‘lishi mumkin.
            raise TelegramError("Telegram bilan aloqa uzildi.", maybe_sent=True) from None
        if not result.get("ok"):
            raise TelegramError(result.get("description") or "Telegram so‘rovni qabul qilmadi.")
        return result["result"]

    def api(self, method: str, **payload):
        request = urllib.request.Request(self._base + method, data=json.dumps(payload).encode("utf-8"),
                                         headers={"Content-Type": "application/json"})
        return self._open(request, self._timeout)

    def send_document(self, chat_id, data: bytes, filename: str, caption: str | None = None) -> dict:
        boundary = secrets.token_hex(16)
        safe_name = filename.replace('"', "").replace("\r", "").replace("\n", "")
        parts = [f'--{boundary}\r\nContent-Disposition: form-data; name="chat_id"\r\n\r\n{chat_id}\r\n']
        if caption:
            parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="caption"\r\n\r\n{caption}\r\n')
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="document"; filename="{safe_name}"\r\n'
                     'Content-Type: application/vnd.openxmlformats-officedocument.wordprocessingml.document\r\n\r\n')
        body = "".join(parts).encode() + data + f"\r\n--{boundary}--\r\n".encode()
        request = urllib.request.Request(self._base + "sendDocument", data=body,
                                         headers={"Content-Type": "multipart/form-data; boundary=" + boundary})
        return self._open(request, 60)
