"""Ekspluatatsiya: bildirishnomalar (bot+veb uchun yagona), cheklovlar, sog‘liq, zaxira/tiklash, monitor.

Hammasi vaqtinchalik papkalarda; Telegram'ga so‘rov yuborilmaydi.
"""
from __future__ import annotations

import json
import shutil
import sqlite3
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from ihujjat.bootstrap import build_container  # noqa: E402
from ihujjat.config import load_settings  # noqa: E402
from ihujjat.infrastructure.legacy import install_legacy_paths  # noqa: E402

install_legacy_paths(load_settings())


class NotificationsTest(unittest.TestCase):
    """Bir xil ilgak bot paneli va sayt paneli uchun ishlaydi; xabarlar ishonchli navbatga (outbox) tushadi."""

    def setUp(self):
        from accounts import AccountStore
        from billing import BillingStore
        from special import Special
        from ihujjat.infrastructure import notifications
        notifications.install("", None)     # ishchi yo‘q — hech narsa yuborilmaydi, faqat navbat
        self.db = sqlite3.connect(":memory:")
        accounts = AccountStore(self.db)
        accounts.set_owner(1)
        self.billing = BillingStore(self.db, accounts)
        self.special = Special(SimpleNamespace(companies=SimpleNamespace(db=self.db), accounts=accounts))

    def queued(self):
        return [(chat, json.loads(p)["text"]) for chat, p in
                self.db.execute("SELECT chat_id, payload FROM web_outbox WHERE kind='message' ORDER BY id")]

    def test_credit_notifies_once_per_payment(self):
        self.billing.ensure(42)
        self.assertTrue(self.billing.credit(1, 42, 5000, "Click #1", "k1"))
        self.assertFalse(self.billing.credit(1, 42, 5000, "Click #1", "k1"))  # takroriy bosish
        sent = self.queued()
        self.assertEqual(len(sent), 1)
        self.assertEqual(sent[0][0], 42)
        self.assertIn("+5 000 Ucoin", sent[0][1])

    def test_special_decision_notifies_only_on_change(self):
        self.special.decide(1, 77, "approved")
        self.special.decide(1, 77, "approved")
        self.special.decide(1, 77, "revoked")
        sent = self.queued()
        self.assertEqual(len(sent), 2)
        self.assertTrue(sent[0][1].startswith("🔐 Maxsus bo‘limga kirish ruxsati berildi."))
        self.assertTrue(sent[1][1].startswith("🔐 Maxsus bo‘limga kirish ruxsati bekor qilindi."))


class HttpOpsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from ihujjat.interfaces.http.server import create_server
        cls.tmp = Path(tempfile.mkdtemp(prefix="ihujjat-ops-"))
        (cls.tmp / "dist").mkdir()
        runtime = cls.tmp / "runtime"
        runtime.mkdir()
        (runtime / "runtime.json").write_text(json.dumps({"state": "polling", "last_poll_at": "2000-01-01T00:00:00+00:00"}))
        settings = load_settings().with_overrides(runtime_dir=runtime, static_dir=cls.tmp / "dist", auth_mode="local",
                                                  bot_token="", user_id=3003)
        cls.container = build_container(settings)
        cls.server = create_server(cls.container.router(), settings.static_dir, "127.0.0.1", 0, cls.container.auth.resolve)
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def request(self, path, method="GET", data=None, headers=None):
        req = urllib.request.Request(self.base + path, data=json.dumps(data).encode() if data is not None else None,
                                     method=method, headers={"Content-Type": "application/json", **(headers or {})})
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return r.status, json.loads(r.read()), r.headers
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"{}"), e.headers

    def test_health_reports_checks(self):
        status, data, _ = self.request("/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(data["checks"]["db"], "ok")
        self.assertEqual(data["checks"]["bot"], "stale")      # oxirgi polling juda eski
        self.assertIsNone(data["checks"]["backup_age_hours"])

    def test_generate_rate_limited_per_ip(self):
        statuses = [self.request("/api/templates/2703/generate", "POST", {"answers": {}})[0] for _ in range(35)]
        self.assertIn(429, statuses)
        status, _, headers = self.request("/api/templates/2703/generate", "POST", {"answers": {}})
        self.assertEqual((status, headers["Retry-After"]), (429, "60"))
        self.assertEqual(self.request("/api/health")[0], 200)  # boshqa marshrutlar ochiq

    def test_hsts_only_behind_https_proxy(self):
        _, _, plain = self.request("/api/health")
        self.assertIsNone(plain.get("Strict-Transport-Security"))
        _, _, secure = self.request("/api/health", headers={"X-Forwarded-Proto": "https"})
        self.assertIn("max-age=", secure["Strict-Transport-Security"])


class MaintenanceTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="ihujjat-maint-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        runtime = self.tmp / "runtime"
        runtime.mkdir()
        db = sqlite3.connect(runtime / "companies.sqlite3")
        db.execute("CREATE TABLE companies (id TEXT PRIMARY KEY, owner INTEGER NOT NULL, data TEXT NOT NULL)")
        db.execute("INSERT INTO companies VALUES ('a', 1, '{}')")
        db.commit()
        db.close()
        self.settings = load_settings().with_overrides(runtime_dir=runtime, port=1, bot_token="", public_url="")

    def test_backup_verify_and_restore(self):
        from ihujjat.ops import maintenance
        self.assertEqual(maintenance.run("backup", [], self.settings), 0)
        archive = next((self.settings.runtime_dir / "backups").glob("ihujjat-*.zip"))
        self.assertEqual(maintenance.run("verify-backup", [str(archive)], self.settings), 0)
        with sqlite3.connect(self.settings.db_path) as db:
            db.execute("DELETE FROM companies")
        self.assertEqual(maintenance.run("restore", [str(archive)], self.settings), 2)   # --yes kerak
        self.assertEqual(maintenance.run("restore", [str(archive), "--yes"], self.settings), 0)
        with sqlite3.connect(self.settings.db_path) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM companies").fetchone()[0], 1)
        safety = list((self.settings.runtime_dir / "backups").glob("pre-restore-*/companies.sqlite3"))
        self.assertEqual(len(safety), 1)                      # almashtirilgan holat saqlangan
        with sqlite3.connect(safety[0]) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM companies").fetchone()[0], 0)   # o‘chirilgan holat

    def test_corrupted_backup_rejected(self):
        from ihujjat.ops import maintenance
        bad = self.tmp / "bad.zip"
        bad.write_bytes(b"PK\x05\x06" + b"\0" * 18)
        self.assertEqual(maintenance.run("verify-backup", [str(bad)], self.settings), 1)

    def test_preflight_check_flags_missing_token(self):
        from ihujjat.ops import maintenance
        self.assertEqual(maintenance.check([], self.settings.with_overrides(static_dir=self.tmp)), 1)


class MonitorAdapterTest(unittest.TestCase):
    def test_health_targets_web_not_legacy_miniapp(self):
        from ihujjat.ops import monitor as adapter
        import os
        tmp = Path(tempfile.mkdtemp(prefix="ihujjat-mon-"))
        self.addCleanup(shutil.rmtree, tmp, True)
        cwd = os.getcwd()
        self.addCleanup(os.chdir, cwd)
        (tmp / "runtime.json").write_text(json.dumps({"state": "polling",
                                                      "last_poll_at": "2999-01-01T00:00:00+00:00"}))
        module = adapter.prepare(load_settings().with_overrides(runtime_dir=tmp, port=59999, public_url="", bot_token=""))
        issues = module.health_issues(tmp)
        self.assertEqual(set(issues), {"web"})          # 59999 da hech narsa yo‘q; tunnel/miniapp tekshirilmaydi
        seen = []
        issues = module.health_issues(tmp, fetch_=lambda url: seen.append(url) or True)
        self.assertEqual(issues, {})

    def test_supervisor_starts_bot_with_login_hook(self):
        from ihujjat.ops.supervisor import SERVICES
        settings = load_settings()
        bot = next(s for s in SERVICES if s.name == "bot")
        self.assertEqual(Path(bot.command(settings)[1]), settings.base_dir / "run_local.py")
        self.assertIn("monitor", {s.name for s in SERVICES})


if __name__ == "__main__":
    unittest.main()
