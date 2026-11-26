"""Kichik deklarativ router: `@router.get("/api/companies/{id}")`."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any, Callable
from urllib.parse import parse_qs

from ...domain.errors import DomainError

MAX_BODY = 1_000_000


@dataclass
class Request:
    method: str
    path: str
    query: dict[str, list[str]]
    headers: dict[str, str]
    body: bytes = b""
    params: dict[str, str] = field(default_factory=dict)
    client: str = ""
    user: object = None           # domain.models.User | None — server qatlamida aniqlanadi

    @property
    def cookies(self) -> dict[str, str]:
        out: dict[str, str] = {}
        for part in self.headers.get("cookie", "").split(";"):
            if "=" in part:
                key, value = part.strip().split("=", 1)
                out[key] = value
        return out

    @property
    def secure(self) -> bool:
        return self.headers.get("x-forwarded-proto", "") == "https"

    def arg(self, name: str, default: str = "") -> str:
        return (self.query.get(name) or [default])[0]

    def int_arg(self, name: str, default: int) -> int:
        try:
            return int(self.arg(name, str(default)))
        except ValueError:
            return default

    def json(self) -> dict:
        if not self.body:
            return {}
        try:
            data = json.loads(self.body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise DomainError("JSON formati noto‘g‘ri.") from None
        if not isinstance(data, dict):
            raise DomainError("JSON obyekt kutilgan.")
        return data


@dataclass
class Response:
    status: int = 200
    body: bytes = b""
    content_type: str = "application/json; charset=utf-8"
    headers: dict[str, str] = field(default_factory=dict)

    @classmethod
    def json(cls, payload: Any, status: int = 200) -> "Response":
        if isinstance(payload, dict) and "ok" not in payload:
            payload = {"ok": True, **payload}
        return cls(status=status, body=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                   headers={"Cache-Control": "no-store"})

    @classmethod
    def file(cls, data: bytes, filename: str, content_type: str) -> "Response":
        from urllib.parse import quote
        ascii_name = re.sub(r"[^A-Za-z0-9._-]", "_", filename) or "hujjat.docx"
        return cls(body=data, content_type=content_type, headers={
            "Content-Disposition": f"attachment; filename=\"{ascii_name}\"; filename*=UTF-8''{quote(filename)}",
            "Cache-Control": "no-store"})


Handler = Callable[[Request], Response]


class Router:
    def __init__(self):
        self._routes: list[tuple[str, re.Pattern, Handler]] = []

    def add(self, method: str, pattern: str, handler: Handler) -> None:
        regex = "^" + re.sub(r"\{(\w+)\}", r"(?P<\1>[^/]+)", pattern) + "$"
        self._routes.append((method, re.compile(regex), handler))

    def route(self, method: str, pattern: str):
        def decorator(handler: Handler) -> Handler:
            self.add(method, pattern, handler)
            return handler
        return decorator

    def get(self, pattern: str):
        return self.route("GET", pattern)

    def post(self, pattern: str):
        return self.route("POST", pattern)

    def put(self, pattern: str):
        return self.route("PUT", pattern)

    def delete(self, pattern: str):
        return self.route("DELETE", pattern)

    def resolve(self, method: str, path: str) -> tuple[Handler | None, dict[str, str], bool]:
        """(handler, params, path_mavjud). path bor, metod yo‘q bo‘lsa — 405."""
        path_exists = False
        for route_method, regex, handler in self._routes:
            match = regex.match(path)
            if match:
                path_exists = True
                if route_method == method:
                    return handler, match.groupdict(), True
        return None, {}, path_exists
