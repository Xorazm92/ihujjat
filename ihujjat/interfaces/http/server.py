"""HTTP server: API marshrutlash + React SPA (frontend/dist) ni xavfsiz tarqatish."""
from __future__ import annotations

import base64
import gzip
import hashlib
import logging
import mimetypes
import re
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

from ...domain.errors import DomainError, Forbidden, Unauthorized
from .proxy import ProxyPolicy
from .router import MAX_BODY, Request, Response, Router

MAX_UPLOAD = 8_000_000   # admin DOCX shabloni (5 MB) base64 ko‘rinishida

log = logging.getLogger("ihujjat.http")

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "SAMEORIGIN",
    "Referrer-Policy": "same-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=(), payment=()",
    "Cross-Origin-Opener-Policy": "same-origin",
}

INLINE_SCRIPT = re.compile(r"<script(?![^>]*\bsrc=)(?![^>]*type=\"application/ld\+json\")[^>]*>(.*?)</script>", re.S)


def content_security_policy(static_dir: Path) -> str:
    """Qat'iy CSP: skriptlar faqat o‘z domenidan + index.html dagi inline skript(lar) xeshi (mavzu tanlovi).

    Xesh ishga tushganda hisoblanadi — interfeys qayta yig‘ilsa ham mos keladi (server qayta ishga tushganda).
    JSON-LD (`application/ld+json`) bajarilmaydi, CSP ga kirmaydi. Telegram — faqat havola (t.me), ichki skript yo‘q.
    """
    hashes = []
    try:
        html = (Path(static_dir) / "index.html").read_text(encoding="utf-8")
        hashes = sorted({"'sha256-" + base64.b64encode(hashlib.sha256(body.encode()).digest()).decode() + "'"
                         for body in INLINE_SCRIPT.findall(html)})
    except OSError:
        pass
    return "; ".join([
        "default-src 'self'", "script-src " + " ".join(["'self'", *hashes]), "style-src 'self' 'unsafe-inline'",
        "img-src 'self' data: blob:", "font-src 'self' data:", "connect-src 'self'", "manifest-src 'self'",
        "worker-src 'self' blob:", "object-src 'none'", "base-uri 'self'", "form-action 'self'", "frame-ancestors 'self'",
    ])


# Qimmat yoki suiiste'mol qilinishi mumkin bo‘lgan amallar uchun IP bo‘yicha cheklov (so‘rov / daqiqa).
RATE_RULES = [
    ("generate", {"POST"}, re.compile(r"^/api/templates/[^/]+/generate$"), 30),
    ("preview", {"POST"}, re.compile(r"^/api/templates/[^/]+/(preview|validate)$"), 240),
    ("parse", {"POST"}, re.compile(r"^/api/(templates/[^/]+/autofill|requisites/parse)$"), 60),
    ("telegram", {"POST"}, re.compile(r"^/api/archive/\d+/telegram$"), 12),
    ("write", {"POST", "PUT", "DELETE"}, re.compile(r"^/api/(companies|profile|privacy|special|admin)(/|$)"), 120),
]


def _same_origin(headers: dict) -> bool:
    """CSRF himoyasi (cookie SameSite=Lax ga qo‘shimcha): yozuvchi so‘rov boshqa saytdan kelmasin."""
    origin = headers.get("origin")
    if not origin or origin == "null":
        return origin is None
    netloc = urlparse(origin).netloc
    host = headers.get("x-forwarded-host") or headers.get("host", "")
    if netloc == host:
        return True
    hostname = urlparse(origin).hostname or ""
    return hostname in {"localhost", "127.0.0.1", "::1"}

FALLBACK_PAGE = """<!doctype html><html lang="uz"><meta charset="utf-8"><title>iHujjat</title>
<body style="font-family:system-ui;padding:40px;max-width:640px;margin:auto">
<h1>Frontend hali yig‘ilmagan</h1><p>API ishlayapti. Interfeysni yig‘ish uchun:</p>
<pre>python boshqaruv.py build</pre></body></html>""".encode("utf-8")


COMPRESSIBLE = ("text/", "application/javascript", "application/json", "application/xml", "image/svg+xml")


class StaticFiles:
    def __init__(self, root: Path, pages=None):
        self.root = root.resolve()
        self.pages = pages              # seo.SeoRenderer: SPA sahifalari uchun <head>, status, prerender
        self._gz: dict[tuple[str, float], bytes] = {}

    def gzipped(self, path: Path, body: bytes) -> bytes:
        """O‘zgarmas fayllar bir marta siqiladi va xotirada saqlanadi."""
        key = (str(path), path.stat().st_mtime)
        if key not in self._gz:
            if len(self._gz) > 256:
                self._gz.clear()
            self._gz[key] = gzip.compress(body, 9)
        return self._gz[key]

    def page(self, path: str, query: str, host: str, secure: bool) -> Response:
        """SPA sahifasi: SEO renderer bo‘lsa — har URL uchun alohida <head> va to‘g‘ri status."""
        index = self.root / "index.html"
        if not index.is_file():
            return Response(status=200, body=FALLBACK_PAGE, content_type="text/html; charset=utf-8")
        template = index.read_text(encoding="utf-8")
        if self.pages is None:
            return Response(body=template.encode(), content_type="text/html; charset=utf-8", headers={"Cache-Control": "no-cache"})
        origin = self.pages.origin(host, secure)
        if path == "/robots.txt":
            return Response(body=self.pages.robots_txt(origin).encode(), content_type="text/plain; charset=utf-8",
                            headers={"Cache-Control": "public, max-age=3600"})
        if path == "/sitemap.xml":
            return Response(body=self.pages.sitemap_xml(origin).encode(), content_type="application/xml; charset=utf-8",
                            headers={"Cache-Control": "public, max-age=3600"})
        # Takroriy URL'lar → bitta kanonik manzil (301): /catalog/ → /catalog, /index.html → /
        if path == "/index.html" or (len(path) > 1 and path.endswith("/")):
            target = (path[: -len("index.html")] if path.endswith("index.html") else path.rstrip("/")) or "/"
            return Response(status=301, body=b"", content_type="text/plain; charset=utf-8",
                            headers={"Location": target + (f"?{query}" if query else ""), "Cache-Control": "public, max-age=3600"})
        page = self.pages.page(path, parse_qs(query), origin)
        return Response(status=page.status, body=self.pages.render(template, page, origin).encode(),
                        content_type="text/html; charset=utf-8",
                        headers={"Cache-Control": "no-cache", "X-Robots-Tag": page.robots})

    def resolve(self, url_path: str) -> Path | None:
        relative = unquote(url_path).lstrip("/")
        if not relative:
            return None
        candidate = (self.root / relative).resolve()
        if not candidate.is_relative_to(self.root) or not candidate.is_file():
            return None
        return candidate

    def response(self, url_path: str, query: str = "", host: str = "", secure: bool = False) -> Response:
        target = self.resolve(url_path)
        if target is None or target.name == "index.html":  # SPA marshruti
            return self.page(url_path, query, host, secure)
        mime = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
        if mime.startswith("text/") or mime in {"application/javascript", "image/svg+xml"}:
            mime += "; charset=utf-8"
        immutable = "/assets/" in url_path
        response = Response(body=target.read_bytes(), content_type=mime,
                            headers={"Cache-Control": "public, max-age=31536000, immutable" if immutable else "no-cache"})
        response.source = target
        return response


def make_handler(router: Router, static: StaticFiles, resolve_user=lambda token: None, proxy: ProxyPolicy | None = None,
                 upload_allowed=lambda user: False):
    """upload_allowed(user) — katta (MAX_UPLOAD) so‘rov tanasini o‘qishdan OLDIN huquqni tekshiradi."""
    from ...application.auth import RateLimiter
    limiters = {name: RateLimiter(limit, 60) for name, _m, _p, limit in RATE_RULES}
    proxy = proxy or ProxyPolicy()
    csp = content_security_policy(static.root) if getattr(static, "root", None) else None

    class Handler(BaseHTTPRequestHandler):
        server_version = "iHujjat"
        sys_version = ""
        protocol_version = "HTTP/1.1"

        def setup(self):
            super().setup()
            self.connection.settimeout(30)

        def log_message(self, fmt, *args):  # standart stderr shovqinini o‘chirish
            log.debug("%s - %s", self.address_string(), fmt % args)

        def _send(self, response: Response, head_only: bool = False) -> None:
            body = response.body
            extra: dict[str, str] = {}
            if (len(body) > 1024 and response.content_type.startswith(COMPRESSIBLE)
                    and "gzip" in (self.headers.get("Accept-Encoding") or "")):
                source = getattr(response, "source", None)
                body = static.gzipped(source, body) if source else gzip.compress(body, 6)
                extra = {"Content-Encoding": "gzip", "Vary": "Accept-Encoding"}
            self.send_response(response.status)
            headers = {**SECURITY_HEADERS, "Content-Type": response.content_type,
                       "Content-Length": str(len(body)), **response.headers, **extra}
            if csp:
                headers.setdefault("Content-Security-Policy", csp)
            if self.path.startswith("/api/"):
                headers.setdefault("X-Robots-Tag", "noindex, nofollow")   # API hech qachon indekslanmaydi
            if getattr(self, "_https", False):
                headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
            for key, value in headers.items():
                self.send_header(key, value)
            self.end_headers()
            if not head_only:
                self.wfile.write(body)

        def _reject(self, response: Response) -> None:
            """Tana o‘qilmasdan javob: ulanish yopiladi (o‘qilmagan baytlar keyingi so‘rovga aralashmasin)."""
            self.close_connection = True
            response.headers["Connection"] = "close"
            self._send(response)

        def _dispatch(self, method: str) -> None:
            parsed = urlparse(self.path)
            path = parsed.path
            peer = self.client_address[0]
            # Forwarding sarlavhalari faqat ishonchli proksidan (aks holda olib tashlanadi)
            headers = proxy.sanitize(peer, {k.lower(): v for k, v in self.headers.items()})
            self._https = headers.get("x-forwarded-proto") == "https"
            if not path.startswith("/api/"):
                if method not in {"GET", "HEAD"}:
                    return self._reject(Response.json({"ok": False, "error": "Metod ruxsat etilmagan."}, 405))
                host = headers.get("x-forwarded-host") or headers.get("host", "")
                return self._send(static.response(path, parsed.query, host, self._https), head_only=method == "HEAD")
            if "chunked" in headers.get("transfer-encoding", "").lower():
                return self._reject(Response.json({"ok": False, "error": "Content-Length talab qilinadi."}, 411))
            try:
                length = int(headers.get("content-length") or 0)
            except ValueError:
                length = -1
            if length < 0:
                return self._reject(Response.json({"ok": False, "error": "Content-Length noto‘g‘ri."}, 400))
            # 1) marshrut, 2) sessiya, 3) hajm/huquq — va faqat shundan keyin tanani o‘qish
            handler, params, exists = router.resolve(method, path)
            if handler is None:
                status, message = (405, "Metod ruxsat etilmagan.") if exists else (404, "Marshrut topilmadi.")
                return self._reject(Response.json({"ok": False, "error": message, "code": "not_found"}, status))
            if method not in {"GET", "HEAD"} and not _same_origin(headers):
                return self._reject(Response.json({"ok": False, "error": "So‘rov boshqa saytdan yuborilgan.",
                                                   "code": "forbidden"}, 403))
            cookies = Request(method=method, path=path, query={}, headers=headers).cookies
            user = resolve_user(cookies.get("ih_session"))
            limit = MAX_BODY
            if path.startswith("/api/admin/templates") and length > MAX_BODY:
                if user is None:
                    return self._reject(Response.json(Unauthorized("Telegram orqali kiring.").to_dict(), 401))
                if not upload_allowed(user):
                    return self._reject(Response.json(Forbidden("Admin huquqi talab qilinadi.").to_dict(), 403))
                limit = MAX_UPLOAD
            if length > limit:
                return self._reject(Response.json({"ok": False, "error": "So‘rov hajmi juda katta.", "code": "too_large"}, 413))
            body = self.rfile.read(length) if length else b""
            client = proxy.client_ip(peer, headers)
            for name, methods, pattern, _limit in RATE_RULES:
                if method in methods and pattern.match(path):
                    try:
                        limiters[name].check(client)
                    except DomainError as error:
                        response = Response.json(error.to_dict(), error.status)
                        response.headers["Retry-After"] = "60"
                        return self._send(response)
                    break
            request = Request(method=method, path=path, query=parse_qs(parsed.query),
                              headers=headers, body=body, params=params, client=client)
            try:
                request.user = user
                response = handler(request)
            except DomainError as error:
                response = Response.json(error.to_dict(), error.status)
            except Exception:
                log.error("API xatosi %s %s\n%s", method, path, traceback.format_exc())
                response = Response.json({"ok": False, "error": "Serverda kutilmagan xato. Jurnalni tekshiring.",
                                          "code": "internal"}, 500)
            self._send(response)

        def do_GET(self):
            self._dispatch("GET")

        def do_HEAD(self):
            self._dispatch("HEAD")

        def do_POST(self):
            self._dispatch("POST")

        def do_PUT(self):
            self._dispatch("PUT")

        def do_DELETE(self):
            self._dispatch("DELETE")

    return Handler


def create_server(router: Router, static_dir: Path, host: str, port: int, resolve_user=lambda token: None,
                  pages=None, proxy: ProxyPolicy | None = None, upload_allowed=lambda user: False) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer((host, port), make_handler(router, StaticFiles(static_dir, pages), resolve_user,
                                                            proxy, upload_allowed))
    server.daemon_threads = True
    return server
