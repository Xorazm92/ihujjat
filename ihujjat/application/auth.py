"""Kirish use-case'lari: Telegram orqali kirish (ko‘p foydalanuvchi) yoki mahalliy rejim (bitta egasi)."""
from __future__ import annotations

import hashlib
import secrets
import threading
import time
from collections import defaultdict, deque
from typing import Callable

from ..domain.errors import NotFound, TooManyRequests, Unauthorized
from ..domain.models import User
from ..domain.ports import AuthRepository

LOGIN_TTL = 5 * 60
SESSION_TTL = 30 * 24 * 3600


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


class RateLimiter:
    """Oddiy sirpanuvchi oyna: kalit bo‘yicha `limit` ta so‘rov / `window` soniya."""

    def __init__(self, limit: int, window: float):
        self.limit, self.window = limit, window
        self._hits: dict[str, deque] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, key: str) -> None:
        now = time.monotonic()
        with self._lock:
            hits = self._hits[key]
            while hits and now - hits[0] > self.window:
                hits.popleft()
            if len(hits) >= self.limit:
                raise TooManyRequests("Juda ko‘p urinish. Bir daqiqadan keyin qayta urinib ko‘ring.")
            hits.append(now)
            if len(self._hits) > 5000:   # xotira o‘smasin: eskirgan kalitlarni tozalash
                for stale in [k for k, v in self._hits.items() if not v or now - v[-1] > self.window]:
                    del self._hits[stale]


class AuthService:
    def __init__(self, repo: Callable[[], AuthRepository], mode: str, bot_username: Callable[[], str],
                 local_user: User, adopt_legacy: Callable[[int], int] | None = None,
                 on_login: Callable[[int], None] | None = None):
        self._repo, self.mode, self._bot_username = repo, mode, bot_username
        self._local, self._adopt, self._on_login = local_user, adopt_legacy, on_login
        self._start_limit = RateLimiter(8, 60)

    # --- sessiya ---
    def resolve(self, token: str | None) -> User | None:
        if self.mode == "local":
            return self._local
        if not token:
            return None
        found = self._repo().session(token_hash(token))
        if not found:
            return None
        user_id, name = found
        return User(id=user_id, name=name, is_owner=user_id == self._repo().owner_id())

    @staticmethod
    def require(user: User | None) -> User:
        if user is None:
            raise Unauthorized("Bu amal uchun Telegram orqali kiring.")
        return user

    def logout(self, token: str | None) -> None:
        if token and self.mode != "local":
            self._repo().delete_session(token_hash(token))

    # --- Telegram orqali kirish ---
    def start_login(self, client: str, agent: str) -> dict:
        if self.mode == "local":
            return {"mode": "local"}
        username = self._bot_username()
        if not username:
            raise NotFound("Telegram bot hali ishga tushmagan. Biroz kuting va qayta urinib ko‘ring.")
        self._start_limit.check(client)
        nonce = secrets.token_urlsafe(24)
        code = f"{secrets.randbelow(90) + 10}"
        self._repo().create_login(nonce, LOGIN_TTL, code, _describe_agent(agent))
        return {"mode": "telegram", "nonce": nonce, "code": code, "expires_in": LOGIN_TTL,
                "link": f"https://t.me/{username}?start=weblogin_{nonce}", "bot": username}

    def poll_login(self, nonce: str) -> tuple[str, User | None, str | None]:
        """(holat, foydalanuvchi, sessiya tokeni)."""
        found = self._repo().take_login(nonce) if nonce else None
        if not found:
            return "expired", None, None
        state, user_id, name = found
        if state != "confirmed" or user_id is None:
            return state, None, None
        token = secrets.token_urlsafe(32)
        repo = self._repo()
        repo.create_session(token_hash(token), user_id, name, SESSION_TTL)
        is_owner = user_id == repo.owner_id()
        if is_owner and self._adopt:
            self._adopt(user_id)
        if self._on_login:
            self._on_login(user_id)   # hamyon (bot bilan umumiy) — ommaviy xabar va to‘ldirish uchun
        return "confirmed", User(id=user_id, name=name, is_owner=is_owner), token


def _describe_agent(agent: str) -> str:
    a = agent or ""
    browser = next((n for k, n in [("Edg/", "Edge"), ("OPR/", "Opera"), ("YaBrowser", "Yandex"), ("Firefox/", "Firefox"),
                                   ("Chrome/", "Chrome"), ("Safari/", "Safari")] if k in a), "Brauzer")
    system = next((n for k, n in [("Android", "Android"), ("iPhone", "iPhone"), ("iPad", "iPad"), ("Windows", "Windows"),
                                  ("Mac OS", "macOS"), ("Linux", "Linux")] if k in a), "")
    return f"{browser}{', ' + system if system else ''}"
