"""Kritik audit topilmalari uchun regressiya testlari (RELEASE_AUDIT_2026-11-26.md, CRITICAL_REMEDIATION_REPORT.md).

H1 rate-limit aylanib o‘tish · M4 avtorizatsiyasiz katta tana · M1 hujjat/to‘lov izchilligi · M2 yetkazish ishonchliligi ·
C3 toza mashinada tiklash va raqamlar uzluksizligi · H2 test to‘ldirish · sirlar.

Hammasi vaqtinchalik bazalarda; haqiqiy Telegram tokeni ishlatilmaydi, tarmoqqa so‘rov yuborilmaydi
(Telegram o‘rnida soxta gateway yoki lokal HTTP server).
"""
from __future__ import annotations

import http.server
import json
import secrets
import shutil
import socket
import sqlite3
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from ihujjat.bootstrap import build_container  # noqa: E402
from ihujjat.config import load_settings  # noqa: E402
from ihujjat.infrastructure.legacy import install_legacy_paths  # noqa: E402
from ihujjat.interfaces.http.proxy import ProxyPolicy  # noqa: E402
from ihujjat.interfaces.http.server import create_server  # noqa: E402
from test_platform import sample_answers  # noqa: E402

install_legacy_paths(load_settings())
ENGINE = ROOT / "server-package" / "runtime" / "special-engine"


# --------------------------------------------------------------------------- H1: ishonchli proksi
class ProxyPolicyTest(unittest.TestCase):
    def setUp(self):
        self.p = ProxyPolicy()                       # standart: faqat loopback ishonchli

    def test_untrusted_peer_headers_ignored(self):
        h = {"x-forwarded-for": "1.1.1.1", "cf-connecting-ip": "2.2.2.2", "x-real-ip": "3.3.3.3"}
        self.assertEqual(self.p.client_ip("198.51.100.7", h), "198.51.100.7")
        self.assertEqual(self.p.sanitize("198.51.100.7", {**h, "x-forwarded-proto": "https", "host": "a"}), {"host": "a"})

    def test_rightmost_untrusted_wins(self):
        self.assertEqual(self.p.client_ip("127.0.0.1", {"x-forwarded-for": "6.6.6.6, 203.0.113.5"}), "203.0.113.5")
        self.assertEqual(self.p.client_ip("127.0.0.1", {"x-forwarded-for": "203.0.113.5, 127.0.0.1"}), "203.0.113.5")
        self.assertEqual(self.p.client_ip("127.0.0.1", {"x-forwarded-for": "[2001:db8::1]:443"}), "2001:db8::1")

    def test_cf_and_real_ip_ignored_unless_configured(self):
        h = {"cf-connecting-ip": "9.9.9.9", "x-real-ip": "8.8.8.8"}
        self.assertEqual(self.p.client_ip("127.0.0.1", h), "127.0.0.1")
        cf = ProxyPolicy(client_header="cf-connecting-ip")
        self.assertEqual(cf.client_ip("127.0.0.1", h), "9.9.9.9")
        self.assertEqual(cf.client_ip("127.0.0.1", {"cf-connecting-ip": "9.9.9.9, 1.1.1.1"}), "127.0.0.1")

    def test_malformed_chain_falls_back_to_peer(self):
        for bad in ("not-an-ip", "1.2.3.4, evil", ",", "1.2.3.4," * 30):
            self.assertEqual(self.p.client_ip("127.0.0.1", {"x-forwarded-for": bad}), "127.0.0.1", bad)

    def test_invalid_configuration_rejected(self):
        with self.assertRaises(ValueError):
            ProxyPolicy(trusted=["not-a-cidr"])
        with self.assertRaises(ValueError):
            ProxyPolicy(client_header="x-anything")


class _Server:
    """Vaqtinchalik baza + server (Telegram rejimi, sinov sessiyalari)."""

    OWNER, USER = 9101, 9102

    def __init__(self, proxy: ProxyPolicy | None = None):
        from ihujjat.application.auth import token_hash
        from ihujjat.infrastructure.auth_store import SqliteAuthRepository
        self.tmp = Path(tempfile.mkdtemp(prefix="ihujjat-rem-"))
        (self.tmp / "dist").mkdir()
        settings = load_settings().with_overrides(runtime_dir=self.tmp / "runtime", static_dir=self.tmp / "dist",
                                                  auth_mode="telegram", bot_username="test_bot", bot_token="",
                                                  user_id=4747, demo_topup=False)
        self.container = build_container(settings)
        conn = self.container.account._uow().connection
        with conn:
            conn.execute("INSERT OR REPLACE INTO access_settings VALUES ('owner_id', ?)", (str(self.OWNER),))
        repo = SqliteAuthRepository(conn)
        self.cookies = {}
        for role, uid in (("owner", self.OWNER), ("user", self.USER)):
            token = secrets.token_urlsafe(24)
            repo.create_session(token_hash(token), uid, role, 3600)
            self.cookies[role] = f"ih_session={token}"
        self.server = create_server(self.container.router(), settings.static_dir, "127.0.0.1", 0,
                                    self.container.auth.resolve, None, proxy or ProxyPolicy(),
                                    self.container.admin.can_upload)
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def request(self, path, method="GET", data=None, headers=None, raw=None):
        body = raw if raw is not None else (json.dumps(data).encode() if data is not None else None)
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}", data=body, method=method,
                                     headers={"Content-Type": "application/json", **(headers or {})})
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return r.status, r.read(), r.headers
        except urllib.error.HTTPError as e:
            return e.code, e.read(), e.headers


class RateLimitSpoofingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = _Server()

    @classmethod
    def tearDownClass(cls):
        cls.srv.close()

    def setUp(self):
        self.srv.container.auth._start_limit._hits.clear()

    def starts(self, headers_for):
        return [self.srv.request("/api/auth/telegram/start", "POST", {}, headers_for(i))[0] for i in range(14)]

    def test_rotating_forged_single_value_headers_do_not_bypass(self):
        for header in ("CF-Connecting-IP", "X-Real-IP", "True-Client-IP", "X-Client-IP"):
            self.srv.container.auth._start_limit._hits.clear()
            codes = self.starts(lambda i, h=header: {h: f"203.0.113.{i + 10}"})
            self.assertEqual(codes.count(200), 8, header)           # limit 8/daqiqa — soxta IP e'tiborsiz
            self.assertIn(429, codes, header)

    def test_client_prepended_forwarded_for_does_not_bypass(self):
        # Ishonchli proksi o‘zining (haqiqiy) manzilini oxiriga qo‘shadi; mijoz qo‘shgan qiymatlar chapda qoladi.
        codes = self.starts(lambda i: {"X-Forwarded-For": f"198.51.100.{i + 1}, 203.0.113.77"})
        self.assertEqual(codes.count(200), 8)
        self.assertIn(429, codes)

    def test_malformed_forwarded_for_does_not_bypass(self):
        codes = self.starts(lambda i: {"X-Forwarded-For": f"garbage-{i}"})
        self.assertEqual(codes.count(200), 8)


class UntrustedPeerTest(unittest.TestCase):
    """Loopback ishonchli proksi BO‘LMAGANDA: barcha forwarding sarlavhalari olib tashlanadi."""

    @classmethod
    def setUpClass(cls):
        cls.srv = _Server(ProxyPolicy(trusted=["10.255.0.0/16"]))

    @classmethod
    def tearDownClass(cls):
        cls.srv.close()

    def test_rotating_forwarded_for_ignored(self):
        codes = [self.srv.request("/api/auth/telegram/start", "POST", {},
                                  {"X-Forwarded-For": f"203.0.113.{i}"})[0] for i in range(12)]
        self.assertIn(429, codes)

    def test_forged_proto_does_not_enable_secure_or_hsts(self):
        status, _, headers = self.srv.request("/api/health", headers={"X-Forwarded-Proto": "https"})
        self.assertEqual(status, 200)
        self.assertIsNone(headers.get("Strict-Transport-Security"))

    def test_forged_forwarded_host_cannot_pass_csrf(self):
        status, _, _ = self.srv.request("/api/profile", "PUT", {}, {"Origin": "https://evil.example",
                                                                     "X-Forwarded-Host": "evil.example",
                                                                     "Cookie": self.srv.cookies["user"]})
        self.assertEqual(status, 403)


# --------------------------------------------------------------------------- M4: katta tana
class UploadLimitTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = _Server()

    @classmethod
    def tearDownClass(cls):
        cls.srv.close()

    def raw(self, path, length, cookie="", send=100, extra=""):
        """Content-Length katta, lekin tana deyarli yuborilmaydi: server o‘qimasdan javob berishi kerak."""
        s = socket.create_connection(("127.0.0.1", self.srv.port), timeout=5)
        try:
            head = (f"POST {path} HTTP/1.1\r\nHost: 127.0.0.1\r\nContent-Type: application/json\r\n"
                    f"Content-Length: {length}\r\n{cookie and 'Cookie: ' + cookie + chr(13) + chr(10)}{extra}\r\n")
            s.sendall(head.encode() + b"{" * send)
            started = time.monotonic()
            data = s.recv(4096).decode(errors="replace")
            return int(data.split(" ", 2)[1]), time.monotonic() - started, data
        finally:
            s.close()

    def test_unauthenticated_upload_rejected_before_body(self):
        status, elapsed, reply = self.raw("/api/admin/templates", 7_000_000)
        self.assertEqual(status, 401)
        self.assertLess(elapsed, 2.0)                 # 7 MB kutilmadi (oldin — to‘liq o‘qilardi)
        self.assertIn("Connection: close", reply)

    def test_non_admin_upload_rejected_before_body(self):
        status, elapsed, _ = self.raw("/api/admin/templates", 7_000_000, self.srv.cookies["user"])
        self.assertEqual((status, elapsed < 2.0), (403, True))

    def test_oversized_requests_rejected(self):
        self.assertEqual(self.raw("/api/admin/templates", 9_000_000, self.srv.cookies["owner"])[0], 413)  # > 8 MB
        self.assertEqual(self.raw("/api/companies", 2_000_000, self.srv.cookies["user"])[0], 413)         # > 1 MB
        self.assertEqual(self.raw("/api/nope", 5_000_000)[0], 404)                                         # marshrut yo‘q
        self.assertEqual(self.raw("/api/companies", 10, extra="Transfer-Encoding: chunked\r\n")[0], 411)

    def test_admin_upload_within_limit_is_read(self):
        status, body, _ = self.srv.request("/api/admin/templates/analyze", "POST",
                                           raw=json.dumps({"docx": "A" * 2_000_000}).encode(),
                                           headers={"Cookie": self.srv.cookies["owner"]})
        self.assertEqual(status, 422)                 # o‘qildi va tekshirildi (yaroqsiz DOCX), 413/401 emas


# --------------------------------------------------------------------------- M1: hujjat / to‘lov
class PaymentConsistencyTest(unittest.TestCase):
    OWNER = 9301

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="ihujjat-pay-"))
        (self.tmp / "dist").mkdir()
        self.settings = load_settings().with_overrides(runtime_dir=self.tmp / "runtime", static_dir=self.tmp / "dist",
                                                       auth_mode="local", bot_token="", user_id=self.OWNER)
        self.c = build_container(self.settings)
        self.db = sqlite3.connect(self.settings.db_path)
        template = self.c.studio.describe("2703")
        self.answers = sample_answers(template)
        self.c.account.wallet(self._user())                              # hamyon yaratiladi
        from ihujjat.infrastructure.pricing import FREE_DOCUMENTS
        self.db.execute("UPDATE wallets SET free_used=?, balance=1000 WHERE user_id=?", (FREE_DOCUMENTS, self.OWNER))   # bepullar tugagan
        self.db.commit()

    def tearDown(self):
        self.db.close()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _user(self):
        from ihujjat.domain.models import User
        return User(id=self.OWNER, name="t", is_owner=True)

    def balance(self):
        return self.db.execute("SELECT balance FROM wallets WHERE user_id=?", (self.OWNER,)).fetchone()[0]

    def ledger(self):
        return self.db.execute("SELECT COUNT(*), COALESCE(SUM(amount),0) FROM wallet_ledger WHERE owner=?",
                               (self.OWNER,)).fetchone()

    def test_audit_scenario_bot_restart_during_generation(self):
        """Audit: bot Word tayyorlanayotganda qayta ishga tushadi (eski, chegarasiz recover_pending)."""
        template = self.c.studio._templates.get("2703")
        original = template.render_docx
        db_path = self.settings.db_path

        def render_with_bot_restart(answers):
            with sqlite3.connect(db_path) as other:          # boshqa jarayon: eski bot BARCHA held'ni bo‘shatadi
                other.execute("UPDATE billing_reservations SET state='released' WHERE state='held'")
            return original(answers)
        template.render_docx = render_with_bot_restart
        try:
            result = self.c.studio.generate(self.OWNER, "2703", self.answers, "auditcase01")
        finally:
            template.render_docx = original
        self.assertEqual(result["charge"], "paid")
        self.assertEqual(self.balance(), 0)                              # bir marta yechildi
        self.assertEqual(self.ledger(), (1, -1000))
        data, _ = self.c.account.archive_file(self.OWNER, result["document"]["seq"])
        self.assertTrue(data.startswith(b"PK"))                          # hujjat to‘langan va mavjud
        again = self.c.studio.generate(self.OWNER, "2703", self.answers, "auditcase01")
        self.assertEqual(again["document"]["seq"], result["document"]["seq"])
        self.assertEqual(self.ledger(), (1, -1000))                      # takroriy so‘rov — ikkinchi to‘lov yo‘q

    def test_bot_startup_no_longer_releases_web_holds(self):
        from billing import BillingStore
        from accounts import AccountStore
        from ihujjat.infrastructure.billing_guard import install_scoped_recovery
        install_scoped_recovery()
        store = BillingStore(self.db, AccountStore(self.db))
        store.special_allowed = lambda user: True                        # maxsus ruxsatli foydalanuvchi
        store.ensure(77)
        self.db.execute("UPDATE wallets SET balance=5000 WHERE user_id=77")
        self.db.commit()
        for key in ("web_2703_k1", "special:web_sp_r_k2", "mini:abc", "botsession1"):
            store.reserve(77, key)
        store.recover_pending()                                          # bot ishga tushdi
        states = dict(self.db.execute("SELECT request_key, state FROM billing_reservations WHERE owner=77"))
        self.assertEqual(states["web_2703_k1"], "held")
        self.assertEqual(states["special:web_sp_r_k2"], "held")
        self.assertEqual(states["mini:abc"], "released")
        self.assertEqual(states["botsession1"], "released")
        from ihujjat.infrastructure.database import release_stale_web_holds
        self.assertEqual(release_stale_web_holds(self.settings.db_path), 2)   # veb ishga tushdi: oddiy + maxsus

    def test_crash_between_archive_and_settle_locks_document_until_paid(self):
        from ihujjat.domain.errors import PaymentRequired
        from ihujjat.infrastructure.database import release_stale_web_holds
        from ihujjat.infrastructure.repositories import SqliteWalletRepository
        original = SqliteWalletRepository.settle
        SqliteWalletRepository.settle = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("crash"))
        try:
            with self.assertRaises(RuntimeError):
                self.c.studio.generate(self.OWNER, "2703", self.answers, "crashcase01")
        finally:
            SqliteWalletRepository.settle = original
        release_stale_web_holds(self.settings.db_path)                    # veb qayta ishga tushdi
        seq = self.db.execute("SELECT seq FROM generated_documents WHERE owner=?", (self.OWNER,)).fetchone()[0]
        listed = {d["seq"]: d for d in self.c.account.archive(self.OWNER)}
        self.assertFalse(listed[seq]["paid"])
        with self.assertRaises(PaymentRequired):
            self.c.account.archive_file(self.OWNER, seq)                  # to‘lovsiz fayl berilmaydi
        with self.assertRaises(PaymentRequired):
            self.c.account.send_to_telegram(self.OWNER, seq)
        self.assertEqual(self.balance(), 1000)                            # hali yechilmagan
        self.db.execute("UPDATE wallets SET balance=0 WHERE user_id=?", (self.OWNER,))
        self.db.commit()
        with self.assertRaises(PaymentRequired):
            self.c.account.pay_document(self.OWNER, seq)                  # pul yetmaydi
        self.assertEqual(self.ledger(), (0, 0))
        self.db.execute("UPDATE wallets SET balance=1000 WHERE user_id=?", (self.OWNER,))
        self.db.commit()
        self.c.account.pay_document(self.OWNER, seq)
        self.c.account.pay_document(self.OWNER, seq)                      # takror — bepul
        self.assertEqual((self.balance(), self.ledger()), (0, (1, -1000)))
        self.assertTrue(self.c.account.archive_file(self.OWNER, seq)[0].startswith(b"PK"))

    def test_reservation_released_after_settle_is_not_charged_twice(self):
        """Nomuvofiq holat (daftar yozuvi bor, rezerv 'released'): 500 xato va ikkinchi yechim bo‘lmasligi kerak."""
        result = self.c.studio.generate(self.OWNER, "2703", self.answers, "relaftersettle")
        seq = result["document"]["seq"]
        self.db.execute("UPDATE billing_reservations SET state='released' WHERE owner=?", (self.OWNER,))
        self.db.commit()
        before = (self.balance(), self.ledger())
        listed = {d["seq"]: d for d in self.c.account.archive(self.OWNER)}
        self.assertTrue(listed[seq]["paid"])                               # daftar — to‘lov dalili
        self.assertTrue(self.c.account.archive_file(self.OWNER, seq)[0].startswith(b"PK"))
        self.c.account.pay_document(self.OWNER, seq)                       # idempotent, faqat holatni tuzatadi
        self.assertEqual((self.balance(), self.ledger()), before)
        state = self.db.execute("SELECT state FROM billing_reservations WHERE owner=?", (self.OWNER,)).fetchone()[0]
        self.assertEqual(state, "settled")

    def test_insufficient_funds_never_creates_document(self):
        from ihujjat.domain.errors import PaymentRequired
        self.db.execute("UPDATE wallets SET balance=0 WHERE user_id=?", (self.OWNER,))
        self.db.commit()
        with self.assertRaises(PaymentRequired):
            self.c.studio.generate(self.OWNER, "2703", self.answers, "nofunds001")
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM generated_documents").fetchone()[0], 0)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM billing_reservations WHERE state='held'").fetchone()[0], 0)


# --------------------------------------------------------------------------- M2: outbox
class FakeGateway:
    """Telegram o‘rnida: chaqiruvlarni yozib oladi, ssenariy bo‘yicha xato qaytaradi. Tarmoq yo‘q."""

    def __init__(self, script=None):
        self.enabled = True
        self.calls = []
        self.script = list(script or [])
        self.lock = threading.Lock()

    def _next(self):
        with self.lock:
            return self.script.pop(0) if self.script else None

    def api(self, method, **payload):
        with self.lock:
            self.calls.append((method, payload))
        outcome = self._next()
        if outcome is not None:
            raise outcome
        return {"message_id": len(self.calls)}

    def send_document(self, chat_id, data, filename, caption=None):
        with self.lock:
            self.calls.append(("sendDocument", {"chat_id": chat_id}))
        outcome = self._next()
        if outcome is not None:
            raise outcome
        return {"message_id": 500 + len(self.calls), "document": {"file_id": f"F{len(self.calls)}"}}


class OutboxTest(unittest.TestCase):
    def setUp(self):
        from ihujjat.infrastructure.database import connect
        from ihujjat.infrastructure.repositories import SqliteUnitOfWork
        self.tmp = Path(tempfile.mkdtemp(prefix="ihujjat-outbox-"))
        self.path = self.tmp / "db.sqlite3"
        self.gateway = FakeGateway()
        self.now = [1000.0]
        self.factory = lambda: SqliteUnitOfWork(connect(self.path), self.gateway, self.tmp)
        self.conn = self.factory().connection

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def worker(self, **kw):
        from ihujjat.infrastructure.outbox import OutboxWorker
        return OutboxWorker(self.factory, clock=lambda: self.now[0], **kw)

    def state(self, key):
        return self.conn.execute("SELECT state, attempts FROM web_outbox WHERE dedup_key=?", (key,)).fetchone()

    def test_retry_with_backoff_then_single_delivery(self):
        from ihujjat.infrastructure import outbox
        from ihujjat.infrastructure.telegram import TelegramError
        self.gateway.script = [TelegramError("net"), TelegramError("net")]
        outbox.enqueue(self.conn, "message", "m1", 42, {"text": "salom"})
        w = self.worker()
        self.assertEqual(w.process_once(), {"failed": 1})
        self.now[0] += 10
        self.assertEqual(w.process_once(), {})                            # hali vaqti emas (30 s)
        self.now[0] += 25
        self.assertEqual(w.process_once(), {"failed": 1})                 # 2-urinish
        self.now[0] += 61
        self.assertEqual(w.process_once(), {"sent": 1})
        self.now[0] += 10_000
        self.assertEqual(w.process_once(), {})
        self.assertEqual(len([c for c in self.gateway.calls if c[0] == "sendMessage"]), 3)
        self.assertEqual(self.state("m1"), ("sent", 3))

    def test_duplicate_enqueue_sends_once(self):
        from ihujjat.infrastructure import outbox
        self.assertTrue(outbox.enqueue(self.conn, "message", "dup", 1, {"text": "x"}))
        self.assertFalse(outbox.enqueue(self.conn, "message", "dup", 1, {"text": "x"}))
        self.worker().process_once()
        self.worker().process_once()
        self.assertEqual(len(self.gateway.calls), 1)

    def test_permanent_and_ambiguous_failures_not_retried(self):
        from ihujjat.infrastructure import outbox
        from ihujjat.infrastructure.telegram import TelegramError, TelegramHTTPError
        self.gateway.script = [TelegramHTTPError("Forbidden: bot was blocked", 403), TelegramError("timeout", maybe_sent=True)]
        outbox.enqueue(self.conn, "message", "blocked", 1, {"text": "x"})
        outbox.enqueue(self.conn, "message", "timeout", 2, {"text": "y"})
        w = self.worker()
        w.process_once()
        for _ in range(5):
            self.now[0] += 4000
            w.process_once()
        self.assertEqual(self.state("blocked"), ("dead", 1))
        self.assertEqual(self.state("timeout"), ("unknown", 1))         # takror xavfi — avtomatik yuborilmaydi
        self.assertEqual(len(self.gateway.calls), 2)

    def test_rate_limit_and_max_attempts(self):
        from ihujjat.infrastructure import outbox
        from ihujjat.infrastructure.telegram import TelegramError, TelegramHTTPError
        self.gateway.script = [TelegramHTTPError("Too Many Requests", 429, retry_after=7)] + [TelegramError("net")] * 10
        outbox.enqueue(self.conn, "message", "rl", 1, {"text": "x"})
        w = self.worker(max_attempts=3)
        w.process_once()
        nxt = self.conn.execute("SELECT next_attempt_at FROM web_outbox WHERE dedup_key='rl'").fetchone()[0]
        self.assertEqual(nxt, self.now[0] + 7)                              # retry_after hurmat qilinadi
        for _ in range(5):
            self.now[0] += 4000
            w.process_once()
        self.assertEqual(self.state("rl"), ("dead", 3))

    def test_crash_recovery_and_no_token(self):
        from ihujjat.infrastructure import outbox
        outbox.enqueue(self.conn, "message", "inflight", 1, {"text": "x"})
        with self.conn:
            self.conn.execute("UPDATE web_outbox SET state='sending' WHERE dedup_key='inflight'")
        self.assertEqual(self.worker().recover(), 1)
        self.assertEqual(self.state("inflight")[0], "unknown")
        outbox.enqueue(self.conn, "message", "waiting", 1, {"text": "x"})
        self.gateway.enabled = False                                        # token yo‘q
        self.assertEqual(self.worker().process_once(), {})
        self.assertEqual(self.state("waiting"), ("pending", 0))
        self.assertEqual(self.gateway.calls, [])

    def test_concurrent_workers_deliver_each_job_once(self):
        from ihujjat.infrastructure import outbox
        for i in range(30):
            outbox.enqueue(self.conn, "message", f"c{i}", i, {"text": str(i)})
        workers = [self.worker(), self.worker(), self.worker()]
        threads = [threading.Thread(target=w.process_once, kwargs={"limit": 30}) for w in workers]
        [t.start() for t in threads]
        [t.join() for t in threads]
        sent = sorted(p["chat_id"] for m, p in self.gateway.calls)
        self.assertEqual(sent, list(range(30)))                             # har biri aniq bir marta

    def _document(self):
        uow = self.factory()
        with uow.connection:
            uow.connection.execute("INSERT OR REPLACE INTO access_settings VALUES ('archive_channel', ?)",
                                   (json.dumps({"id": -1001, "title": "arxiv"}),))
        row = uow.platform.archive_store.create(5, "web_k1", "Sinov", "2703", "a.docx", b"PK..", {}, {})
        return row["seq"]

    def test_archive_copy_retried_after_network_failure_without_duplicates(self):
        from ihujjat.infrastructure import outbox
        from ihujjat.infrastructure.telegram import TelegramError
        seq = self._document()
        self.gateway.script = [TelegramError("refused")]                    # aniq yetmagan
        outbox.enqueue(self.conn, "archive", f"archive:{seq}", None, {"seq": seq})
        w = self.worker()
        self.assertEqual(w.process_once(), {"failed": 1})
        self.assertEqual(self.conn.execute("SELECT archive_state FROM generated_documents WHERE seq=?", (seq,)).fetchone()[0], "pending")
        self.now[0] += 100
        self.assertEqual(w.process_once(), {"sent": 1})
        self.assertEqual(self.conn.execute("SELECT archive_state, message_id FROM generated_documents WHERE seq=?",
                                           (seq,)).fetchone()[0], "archived")
        self.assertFalse(outbox.enqueue(self.conn, "archive", f"archive:{seq}", None, {"seq": seq}))
        self.now[0] += 100
        w.process_once()
        self.assertEqual(len([c for c in self.gateway.calls if c[0] == "sendDocument"]), 2)  # 1 xato + 1 muvaffaqiyat

    def test_chat_document_no_fallback_after_ambiguous_error(self):
        from ihujjat.infrastructure import outbox
        from ihujjat.infrastructure.telegram import TelegramError
        seq = self._document()
        with self.conn:
            self.conn.execute("UPDATE generated_documents SET archive_state='archived', channel_id=-1001, message_id=7, "
                              "file_id='F1' WHERE seq=?", (seq,))
        self.gateway.script = [TelegramError("timeout", maybe_sent=True)]
        outbox.enqueue(self.conn, "chat_document", f"chatdoc:{seq}", 5, {"seq": seq})
        self.assertEqual(self.worker().process_once(), {"unknown": 1})
        self.assertEqual([c[0] for c in self.gateway.calls], ["copyMessage"])   # file_id/yuklashga o‘tilmadi

    def test_credit_notification_end_to_end(self):
        from accounts import AccountStore
        from billing import BillingStore
        from ihujjat.infrastructure import notifications
        w = self.worker()
        notifications.install("", w)
        store = BillingStore(self.conn, AccountStore(self.conn))
        AccountStore(self.conn).set_owner(1)
        store.ensure(42)
        store.credit(1, 42, 3000, "Click #9", "pay-9")
        store.credit(1, 42, 3000, "Click #9", "pay-9")                     # takroriy
        w.process_once()
        msgs = [p for m, p in self.gateway.calls if m == "sendMessage"]
        self.assertEqual(len(msgs), 1)
        self.assertEqual(msgs[0]["chat_id"], 42)
        notifications.install("", None)


# --------------------------------------------------------------------------- C3: toza mashinada tiklash
@unittest.skipUnless(ENGINE.is_dir(), "maxsus dvigatel yo‘q")
class CleanMachineRestoreTest(unittest.TestCase):
    OWNER = 9501

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="ihujjat-dr-"))
        (self.tmp / "dist").mkdir()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def settings(self, runtime):
        return load_settings().with_overrides(runtime_dir=runtime, static_dir=self.tmp / "dist", auth_mode="local",
                                              bot_token="", user_id=self.OWNER, port=1, public_url="")

    def populate(self, runtime):
        runtime.mkdir(parents=True)
        shutil.copytree(ENGINE, runtime / "special-engine")
        (runtime / "special-config.json").write_text(json.dumps({"engine_root": "special-engine",
                                                                 "db_path": "special-numbering.sqlite3"}))
        c = build_container(self.settings(runtime))
        conn = c.account._uow().connection
        with conn:
            conn.execute("INSERT OR REPLACE INTO access_settings VALUES ('owner_id', ?)", (str(self.OWNER),))
        return c

    def special_answers(self):
        return {"name": "«ALFA» MCHJ", "inn": "308123456", "address": "Toshkent sh.", "tariff": "standart",
                "amount": "1500000", "start": "01.01.2027", "end": "31.12.2027", "contract_date": "20.11.2026"}

    @staticmethod
    def table_counts(path):
        with sqlite3.connect(path) as db:
            names = [r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")]
            return {n: db.execute(f'SELECT COUNT(*) FROM "{n}"').fetchone()[0] for n in names}

    def issued_numbers(self, runtime):
        with sqlite3.connect(runtime / "special-numbering.sqlite3") as db:
            return sorted(r[0] for r in db.execute("SELECT number FROM contracts"))

    def test_restore_on_clean_machine_keeps_numbering_unique(self):
        from ihujjat.ops import maintenance
        src = self.tmp / "src" / "runtime"
        c = self.populate(src)
        standard = sample_answers(c.studio.describe("2703"))
        docs = [c.studio.generate(self.OWNER, "2703", standard, f"src{i}aaaa")["document"]["document_id"] for i in range(3)]
        issuer = c.studio.describe("sp_r", self.OWNER)["issuers"][0]["id"]
        c.studio.generate(self.OWNER, "sp_r", self.special_answers(), "srcspecial1", issuer=issuer)
        issued_before = self.issued_numbers(src)
        source_counts = self.table_counts(src / "companies.sqlite3")
        self.assertEqual(maintenance.run("backup", [], self.settings(src)), 0)
        archive = next((src / "backups").glob("ihujjat-*.zip"))

        dst = self.tmp / "clean-machine" / "runtime"                       # BO‘SH: na baza, na sozlama, na dvigatel
        self.assertFalse(dst.exists())
        self.assertEqual(maintenance.run("restore", [str(archive), "--yes"], self.settings(dst)), 0)
        report = json.loads((dst / "restore-status.json").read_text())
        self.assertIn("special-config.json", report["configs_restored"])
        self.assertGreater(report["engine_files_restored"], 0)
        with sqlite3.connect(dst / "companies.sqlite3") as db:
            self.assertEqual(db.execute("PRAGMA integrity_check").fetchone()[0], "ok")
            self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])
        restored_counts = self.table_counts(dst / "companies.sqlite3")
        self.assertEqual(restored_counts, source_counts)                   # har bir jadval: qator soni bir xil
        self.assertEqual(source_counts["generated_documents"], 4)          # 3 oddiy + 1 maxsus

        # Ilova tiklangan bazada ishga tushadi va ishlaydi
        restored = build_container(self.settings(dst))
        server = create_server(restored.router(), self.tmp / "dist", "127.0.0.1", 0, restored.auth.resolve)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{server.server_address[1]}/api/health", timeout=10) as r:
                self.assertEqual(json.loads(r.read())["checks"]["db"], "ok")
        finally:
            server.shutdown()
            server.server_close()
        new_doc = restored.studio.generate(self.OWNER, "2703", standard, "afterrestore1")["document"]["document_id"]
        self.assertNotIn(new_doc, docs)
        self.assertGreater(int(new_doc.rsplit("-", 1)[1]), 3 + 99)         # bo‘shliq bilan, takrorsiz
        restored.studio.generate(self.OWNER, "sp_r", self.special_answers(), "afterrestore2", issuer=issuer)
        after = self.issued_numbers(dst)
        self.assertEqual(len(after), 1)
        self.assertGreater(after[0], max(issued_before) + 99)              # avval berilgan raqam qayta berilmadi

    def test_restore_over_existing_db_keeps_high_water_mark(self):
        from ihujjat.ops import maintenance
        runtime = self.tmp / "same" / "runtime"
        c = self.populate(runtime)
        standard = sample_answers(c.studio.describe("2703"))
        c.studio.generate(self.OWNER, "2703", standard, "hw1aaaaaa")
        self.assertEqual(maintenance.run("backup", [], self.settings(runtime)), 0)
        archive = next((runtime / "backups").glob("ihujjat-*.zip"))
        for i in range(4):                                                  # zaxiradan KEYIN berilgan raqamlar
            c.studio.generate(self.OWNER, "2703", standard, f"hwafter{i}aa")
        self.assertEqual(maintenance.run("restore", [str(archive), "--yes"], self.settings(runtime)), 0)
        restored = build_container(self.settings(runtime))
        new_doc = restored.studio.generate(self.OWNER, "2703", standard, "hwnew0001")["document"]["document_id"]
        self.assertEqual(int(new_doc.rsplit("-", 1)[1]), 6)                 # 1..5 berilgan → 6 (bo‘shliqsiz, takrorsiz)
        self.assertTrue(list((runtime / "backups").glob("pre-restore-*/companies.sqlite3")))


# --------------------------------------------------------------------------- H2 va sirlar
class ConfigSecurityTest(unittest.TestCase):
    def test_demo_topup_off_by_default_and_never_with_public_url(self):
        base = load_settings(environ={"TELEGRAM_BOT_TOKEN": "", "WEB_DEMO_TOPUP": ""})
        self.assertFalse(base.demo_topup)
        on = load_settings(environ={"WEB_DEMO_TOPUP": "1", "PUBLIC_URL": ""})
        self.assertTrue(on.topup_allowed)
        prod = load_settings(environ={"WEB_DEMO_TOPUP": "1", "PUBLIC_URL": "https://hujjat.example.uz"})
        self.assertFalse(prod.topup_allowed)

    def test_gateway_errors_never_contain_token(self):
        from ihujjat.infrastructure.telegram import TelegramError, TelegramGateway

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                self.rfile.read(int(self.headers.get("Content-Length") or 0))
                body = json.dumps({"ok": False, "description": "Unauthorized"}).encode()
                self.send_response(401)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *a):
                pass
        srv = http.server.HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        token = "123456:SECRET-TOKEN-VALUE"
        try:
            gw = TelegramGateway(token, api_base=f"http://127.0.0.1:{srv.server_address[1]}")
            with self.assertRaises(TelegramError) as ctx:
                gw.api("getMe")
            text = f"{ctx.exception} {ctx.exception!r} {getattr(ctx.exception, 'url', '')} {getattr(ctx.exception, 'filename', '')}"
            self.assertNotIn("SECRET-TOKEN-VALUE", text)
            self.assertEqual(ctx.exception.code, 401)
        finally:
            srv.shutdown()
            srv.server_close()


# --------------------------------------------------------------------------- H4 / M3: ruxsatlar va systemd
class HardeningTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="ihujjat-perm-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def test_permission_audit_and_fix_on_isolated_copy(self):
        import os
        from ihujjat.ops import permissions
        runtime = self.tmp / "runtime"
        (runtime / "backups").mkdir(parents=True)
        os.chmod(runtime, 0o775)
        for name, mode in (("companies.sqlite3", 0o664), ("companies.sqlite3-wal", 0o644),
                           ("privacy-config.json", 0o644), ("backups/ihujjat-x.zip", 0o644)):
            (runtime / name).write_bytes(b"x")
            os.chmod(runtime / name, mode)
        (runtime / "special-config.json").write_text('{"db_path": "num.sqlite3", "engine_root": "e"}')
        (runtime / "num.sqlite3").write_bytes(b"x")
        os.chmod(runtime / "num.sqlite3", 0o664)
        (self.tmp / ".env").write_text("TELEGRAM_BOT_TOKEN=x")
        os.chmod(self.tmp / ".env", 0o644)
        settings = load_settings(base_dir=self.tmp, environ={"BOT_RUNTIME_DIR": str(runtime)})
        found = {f.path.name: f for f in permissions.audit(settings)}
        for name in ("runtime", "companies.sqlite3", "companies.sqlite3-wal", "privacy-config.json",
                     "ihujjat-x.zip", "num.sqlite3", ".env"):
            self.assertIn(name, found)
        self.assertEqual(permissions.run([], settings), 1)                  # standart: faqat hisobot
        self.assertEqual(oct((runtime / "companies.sqlite3").stat().st_mode & 0o777), "0o664")
        self.assertEqual(permissions.run(["--fix"], settings), 0)
        self.assertEqual(permissions.audit(settings), [])
        self.assertEqual(oct(runtime.stat().st_mode & 0o777), "0o700")
        self.assertEqual(oct((runtime / "companies.sqlite3").stat().st_mode & 0o777), "0o600")
        self.assertEqual((runtime / "companies.sqlite3").read_bytes(), b"x")   # mazmun o‘zgarmaydi

    def test_unit_template_hardening(self):
        from ihujjat.ops.supervisor import _unit_text
        settings = load_settings()
        web = _unit_text(settings, "web", ["-m", "ihujjat", "serve"], strict=True)
        bot = _unit_text(settings, "bot", ["run_local.py"])
        for text in (web, bot):
            unit, service = text.split("\n[Service]\n")
            self.assertIn("StartLimitIntervalSec=0", unit)               # [Service] da e'tiborsiz qolardi
            self.assertNotIn("StartLimitIntervalSec", service)
            for key in ("UMask=0077", "NoNewPrivileges=yes", "PrivateTmp=yes", "RestrictSUIDSGID=yes"):
                self.assertIn(key, service)
        self.assertIn("ProtectSystem=strict", web)
        self.assertIn(f"ReadWritePaths={settings.runtime_dir.resolve()}", web)
        self.assertNotIn("ProtectSystem", bot)

    def test_content_security_policy_allows_only_own_and_hashed_inline_scripts(self):
        import base64
        import hashlib
        from ihujjat.interfaces.http.server import content_security_policy
        static = self.tmp / "dist"
        static.mkdir()
        inline = "document.documentElement.classList.add('dark')"
        (static / "index.html").write_text(
            f"<!doctype html><script>{inline}</script><script type=\"application/ld+json\">{{}}</script>"
            "<script type=\"module\" src=\"/assets/a.js\"></script>", encoding="utf-8")
        csp = content_security_policy(static)
        digest = base64.b64encode(hashlib.sha256(inline.encode()).digest()).decode()
        self.assertIn(f"script-src 'self' 'sha256-{digest}'", csp)
        self.assertEqual(csp.count("sha256-"), 1)                        # JSON-LD va tashqi skript xeshlanmaydi
        for part in ("default-src 'self'", "object-src 'none'", "frame-ancestors 'self'", "base-uri 'self'"):
            self.assertIn(part, csp)
        self.assertNotIn("unsafe-eval", csp)
        container = build_container(load_settings().with_overrides(runtime_dir=self.tmp / "rt", static_dir=static,
                                                                   auth_mode="local", bot_token="", user_id=1))
        server = create_server(container.router(), static, "127.0.0.1", 0, container.auth.resolve)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{server.server_address[1]}/", timeout=10) as r:
                self.assertEqual(r.headers["Content-Security-Policy"], csp)
        finally:
            server.shutdown()
            server.server_close()

    def test_internal_error_response_is_generic(self):
        srv = _Server()
        self.addCleanup(srv.close)
        original = srv.container.account.wallet
        srv.container.account.wallet = lambda *a, **k: (_ for _ in ()).throw(
            RuntimeError("secret-path /home/x token=123456:SECRET"))
        try:
            status, body, _ = srv.request("/api/wallet", headers={"Cookie": srv.cookies["user"]})
        finally:
            srv.container.account.wallet = original
        self.assertEqual(status, 500)
        self.assertNotIn(b"SECRET", body)
        self.assertNotIn(b"secret-path", body)


# --------------------------------------------------------------------------- C4 / H3: yangilangan siyosat
class PrivacyPolicyTest(unittest.TestCase):
    USER = 5555
    LEGAL = ROOT / "outputs" / "ihujjat-legal"

    def setUp(self):
        import re
        self.tmp = Path(tempfile.mkdtemp(prefix="ihujjat-policy-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        (self.tmp / "dist").mkdir()
        self.runtime = self.tmp / "runtime"
        self.runtime.mkdir()
        self.config = {"enabled": True, "operator_name": "Sinov Operator", "contact": "@sinov", "retention_days": 90}
        self.write_config()
        self.resolved = self.tmp / "legal-resolved"
        self.raw = self.tmp / "legal-raw"
        for target, resolve in ((self.resolved, True), (self.raw, False)):
            shutil.copytree(self.LEGAL / "2026-11-26.3", target / "2026-11-26.3")
            if resolve:                                   # yuridik tekshiruvdan keyingi holatni taqlid qilish
                for f in (target / "2026-11-26.3").iterdir():
                    f.write_text(re.sub(r"\[TASDIQLANSIN[^\]]*\]", "(tasdiqlangan)", f.read_text(encoding="utf-8")),
                                 encoding="utf-8")

    def write_config(self):
        (self.runtime / "privacy-config.json").write_text(json.dumps(self.config), encoding="utf-8")

    def container(self, legal):
        settings = load_settings().with_overrides(runtime_dir=self.runtime, static_dir=self.tmp / "dist",
                                                  auth_mode="telegram", bot_username="b", bot_token="",
                                                  legal_dir=legal)
        return build_container(settings)

    def privacy(self, legal):
        return self.container(legal).account._uow().platform.privacy

    def accept(self, privacy):
        """Bot `privacy:accept` bilan bir xil yozuvlar."""
        from datetime import datetime, timezone
        at = datetime.now(timezone.utc).isoformat()
        with privacy.db:
            privacy.db.execute("INSERT OR REPLACE INTO privacy_consents VALUES (?,?,?,?,NULL)",
                               (self.USER, privacy.version, privacy.digest, at))
            privacy.db.execute("INSERT INTO privacy_events(owner,action,digest,created_at) VALUES (?,?,?,?)",
                               (self.USER, "accept", privacy.digest, at))

    def test_not_activated_without_policy_version(self):
        from ihujjat.infrastructure.privacy_policy import status
        privacy = self.privacy(self.resolved)
        self.assertEqual(privacy.version, "2026-11-30.1")                 # amaldagi matn + narx tuzatishi
        self.assertEqual(status(self.raw, self.config)[0], "pending")

    def test_unconfirmed_draft_is_never_activated(self):
        from ihujjat.infrastructure.privacy_policy import status
        self.config["policy_version"] = "2026-11-26.3"
        self.write_config()
        privacy = self.privacy(self.raw)                  # [TASDIQLANSIN] belgilari qolgan
        self.assertEqual(privacy.version, "2026-11-30.1")   # amaldagi versiya ishlashda davom etadi
        state, note = status(self.raw, self.config)
        self.assertEqual(state, "invalid")
        self.assertIn("tasdiqlanmagan", note)

    def test_activation_requires_reconsent_and_preserves_history(self):
        from types import SimpleNamespace
        from ihujjat.infrastructure.privacy_policy import status
        old = self.privacy(self.resolved)
        self.accept(old)
        self.assertTrue(old.valid(self.USER))
        old_digest = old.digest

        self.config["policy_version"] = "2026-11-26.3"
        self.write_config()
        c = self.container(self.resolved)
        new = c.account._uow().platform.privacy
        self.assertEqual(new.version, "2026-11-26.3")
        self.assertNotEqual(new.digest, old_digest)
        self.assertFalse(new.valid(self.USER))                              # qayta rozilik shart
        self.assertEqual(status(self.resolved, self.config)[0], "active")
        db = new.db
        self.assertEqual({r[0] for r in db.execute("SELECT version FROM privacy_documents")},
                         {"2026-10-16.2", "2026-11-30.1", "2026-11-26.3"})    # barcha versiyalar matni saqlangan
        self.assertEqual(db.execute("SELECT digest FROM privacy_events WHERE owner=?", (self.USER,)).fetchall(),
                         [(old_digest,)])                                    # eski rozilik hodisasi tegilmagan
        text = c.account.legal("privacy")
        self.assertEqual(text["version"], "2026-11-26.3")
        for needle in ("veb-sayt", "ih_session", "IP-manzil", "localStorage", "Sinov Operator", "@sinov"):
            self.assertIn(needle, text["text"])
        self.assertNotIn("{{", text["text"])
        self.assertNotIn("TASDIQLANSIN", text["text"])

        # Bot jarayoni (boshqa Privacy obyekti) aynan shu versiya va xeshni ko‘radi — kirish sikli bo‘lmaydi
        from privacy import Privacy
        bot_side = Privacy(SimpleNamespace(companies=SimpleNamespace(db=db)), dict(self.config))
        self.assertEqual((bot_side.version, bot_side.digest), (new.version, new.digest))
        sent = []
        bot_side.send = lambda user, text, rows=None: sent.append(text)
        bot_side.prompt(self.USER)
        self.assertIn("veb-sayt", sent[0])
        self.accept(bot_side)
        self.assertTrue(new.valid(self.USER))
        self.assertEqual(db.execute("SELECT COUNT(*) FROM privacy_events WHERE owner=?", (self.USER,)).fetchone()[0], 2)


# --------------------------------------------------------------------------- Monitor va Cloudflare
class MonitorUserAgentTest(unittest.TestCase):
    """Cloudflare standart "Python-urllib" ni 403 bilan bloklaydi — monitor sog‘lom saytni "ochilmayapti" derdi."""

    def test_health_checks_send_own_user_agent(self):
        import io
        import os
        import urllib.request
        from ihujjat.ops import monitor as adapter
        tmp = Path(tempfile.mkdtemp(prefix="ihujjat-mon-ua-"))
        self.addCleanup(shutil.rmtree, tmp, True)
        cwd = os.getcwd()
        self.addCleanup(os.chdir, cwd)
        (tmp / "runtime.json").write_text(json.dumps({"state": "polling", "last_poll_at": "2999-01-01T00:00:00+00:00"}))
        module = adapter.prepare(load_settings().with_overrides(runtime_dir=tmp, port=59998, public_url="", bot_token=""))
        seen = []

        class Reply(io.BytesIO):
            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

        def fake_urlopen(request, timeout=None):
            seen.append(request)
            agent = request.get_header("User-agent") if isinstance(request, urllib.request.Request) else None
            if not agent or agent.startswith("Python-urllib"):
                raise urllib.error.HTTPError(getattr(request, "full_url", str(request)), 403, "Forbidden", None, None)
            return Reply(b'{"ok": true}')
        original = urllib.request.urlopen
        urllib.request.urlopen = fake_urlopen
        try:
            issues = module.health_issues(tmp)
        finally:
            urllib.request.urlopen = original
        self.assertTrue(seen)
        self.assertNotIn("web", issues)                                     # 403 bo‘lganda "web" muammo chiqardi
        self.assertTrue(all(r.get_header("User-agent", "").startswith("iHujjat-monitor/") for r in seen))


# --------------------------------------------------------------------------- Narx: 100 ta bepul hujjat
class PricingTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="ihujjat-price-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def test_old_wallets_table_is_migrated_without_data_loss(self):
        from accounts import AccountStore
        from billing import BillingStore
        from ihujjat.infrastructure.pricing import FREE_DOCUMENTS, install, migrate_wallets
        db = sqlite3.connect(self.tmp / "old.sqlite3")
        db.execute("CREATE TABLE wallets (user_id INTEGER PRIMARY KEY,balance INTEGER NOT NULL DEFAULT 0 CHECK(balance>=0),"
                   "free_used INTEGER NOT NULL DEFAULT 0 CHECK(free_used>=0 AND free_used<=5))")
        db.executemany("INSERT INTO wallets VALUES (?,?,?)", [(1, 198000, 4), (2, 0, 5), (3, 7000, 0)])
        db.commit()
        install()
        store = BillingStore(db, AccountStore(db))                      # o‘rnatilgan ilgak migratsiyani bajaradi
        sql = db.execute("SELECT sql FROM sqlite_master WHERE name='wallets'").fetchone()[0]
        self.assertNotIn("free_used<=5", sql.replace(" ", ""))
        self.assertEqual(db.execute("SELECT * FROM wallets ORDER BY user_id").fetchall(), [(1, 198000, 4), (2, 0, 5), (3, 7000, 0)])
        self.assertFalse(migrate_wallets(db))                            # idempotent
        self.assertEqual(store.summary(2)["free_left"], FREE_DOCUMENTS - 5)
        with db:                                                         # eski cheklov 6 ni rad etardi
            db.execute("UPDATE wallets SET free_used=50 WHERE user_id=2")
        self.assertEqual(store.summary(2)["free_left"], FREE_DOCUMENTS - 50)
        with self.assertRaises(sqlite3.IntegrityError):                  # manfiy qiymat hali ham taqiqlangan
            with db:
                db.execute("UPDATE wallets SET free_used=-1 WHERE user_id=2")
        self.assertEqual(db.execute("PRAGMA integrity_check").fetchone()[0], "ok")

    def test_free_documents_beyond_five_and_wallet_reports_total(self):
        from ihujjat.domain.models import User
        from ihujjat.infrastructure.pricing import FREE_DOCUMENTS
        settings = load_settings().with_overrides(runtime_dir=self.tmp / "rt", static_dir=self.tmp, auth_mode="local",
                                                  bot_token="", user_id=4242)
        c = build_container(settings)
        answers = sample_answers(c.studio.describe("2703"))
        c.account.wallet(User(id=4242, name="t", is_owner=True))
        charges = [c.studio.generate(4242, "2703", answers, f"free{i:04d}x")["charge"] for i in range(7)]
        self.assertEqual(charges, ["free"] * 7)                          # oldin 6-hujjat pullik edi
        w = c.account.wallet(User(id=4242, name="t", is_owner=True))
        data = w if isinstance(w, dict) else w.to_dict()
        wallet = data.get("wallet", data)
        self.assertEqual((wallet["free_left"], wallet["free_total"]), (FREE_DOCUMENTS - 7, FREE_DOCUMENTS))

    def test_terms_amendment_requires_reconsent_and_keeps_history(self):
        from types import SimpleNamespace
        from privacy import Privacy
        from ihujjat.infrastructure.privacy_policy import install as install_policy
        install_policy(ROOT / "outputs" / "ihujjat-legal")
        db = sqlite3.connect(self.tmp / "p.sqlite3")
        config = {"enabled": True, "operator_name": "Sinov", "contact": "@sinov", "retention_days": 90}
        p = Privacy(SimpleNamespace(companies=SimpleNamespace(db=db)), dict(config))
        self.assertEqual(p.version, "2026-11-30.1")
        terms = p.document("terms")
        self.assertIn("Birinchi 100 ta muvaffaqiyatli yuborilgan hujjat bepul.", terms)
        self.assertNotIn("Birinchi 5 ta", terms)
        self.assertIn("Versiya: 2026-11-30.1", terms)
        with db:                                                         # eski versiyaga berilgan rozilik
            db.execute("INSERT INTO privacy_consents VALUES (7,'2026-10-16.2','old',datetime('now'),NULL)")
        self.assertFalse(p.valid(7))                                      # qayta rozilik shart
        self.assertEqual({r[0] for r in db.execute("SELECT version FROM privacy_documents")}, {"2026-10-16.2", "2026-11-30.1"})


if __name__ == "__main__":
    unittest.main()
