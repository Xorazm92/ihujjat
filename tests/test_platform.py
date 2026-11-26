"""iHujjat platformasi testlari: vaqtinchalik bazada, real ma'lumotlarga tegmaydi.

Ishga tushirish:  python -m unittest discover -s tests -v
"""
from __future__ import annotations

import json
import shutil
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from ihujjat.bootstrap import build_container  # noqa: E402
from ihujjat.config import load_settings  # noqa: E402
from ihujjat.interfaces.http.server import create_server  # noqa: E402

REQUISITES = ("«GLOBAL TECH SOLUTIONS» MChJ\nSTIR: 309876543\nX/r: 20208000900123456789\n"
              "Bank: ATIB «Ipoteka bank» Yunusobod filiali\nMFO: 00423\n"
              "Manzil: Toshkent sh., Chilonzor tumani, 42-uy\nRahbar: Rahimov Sardor Alisherovich\n"
              "Telefon: +998 90 123 45 67")


def sample_answers(template: dict) -> dict[str, str]:
    answers = dict(template["defaults"])
    for f in template["fields"]:
        if f["id"] in answers or f["optional"]:
            continue
        answers[f["id"]] = (f["choices"][0] if f["choices"] else
                            {"digits": "1" * (f["digits"] or 0), "money": "5000000", "day": "10",
                             "date": "01.12.2026"}.get(f["kind"], "Sinov qiymati"))
    return answers


class PlatformTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="ihujjat-test-"))
        static = cls.tmp / "dist"
        static.mkdir()
        (static / "index.html").write_text("<!doctype html><div id=root></div>", encoding="utf-8")
        (static / "assets").mkdir()
        (static / "assets" / "app.js").write_text("console.log(1)", encoding="utf-8")
        settings = load_settings().with_overrides(runtime_dir=cls.tmp / "runtime", static_dir=static,
                                                  user_id=1001, port=0, auth_mode="local", bot_token="",
                                                  demo_topup=True)   # mahalliy test muhiti: ataylab yoqilgan
        cls.container = build_container(settings)
        cls.server = create_server(cls.container.router(), static, "127.0.0.1", 0, cls.container.auth.resolve)
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def call(self, path: str, method: str = "GET", data=None):
        body = json.dumps(data).encode() if data is not None else None
        req = urllib.request.Request(self.base + path, data=body, method=method,
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                raw, status, ctype = resp.read(), resp.status, resp.headers.get("Content-Type", "")
        except urllib.error.HTTPError as error:
            raw, status, ctype = error.read(), error.code, error.headers.get("Content-Type", "")
        return status, (json.loads(raw) if "json" in ctype else raw)

    # --- tizim ---
    def test_health_and_spa(self):
        status, data = self.call("/api/health")
        self.assertEqual(status, 200)
        self.assertTrue(data["ok"])
        status, raw = self.call("/studio/2703")
        self.assertEqual(status, 200)
        self.assertIn(b"id=root", raw)

    def test_static_path_traversal_blocked(self):
        status, raw = self.call("/assets/../../../../etc/passwd")
        self.assertNotIn(b"root:", raw)
        status, raw = self.call("/%2e%2e/%2e%2e/config.py")
        self.assertNotIn(b"Settings", raw)

    def test_unknown_route_and_method(self):
        self.assertEqual(self.call("/api/nope")[0], 404)
        self.assertEqual(self.call("/api/health", "DELETE")[0], 405)

    # --- katalog ---
    def test_catalog_tree_and_search(self):
        status, tree = self.call("/api/catalog/tree")
        self.assertEqual(status, 200)
        self.assertGreaterEqual(tree["total"], 660)
        self.assertIn("contracts", tree["roots"])
        _, found = self.call("/api/catalog/documents?q=ijara&limit=5")
        self.assertGreater(found["total"], 5)
        _, cyr = self.call("/api/catalog/documents?q=" + urllib.request.quote("ижара"))
        self.assertGreater(cyr["total"], 5)
        _, node = self.call("/api/catalog/documents?node=contracts.1&limit=100")
        self.assertTrue(all(d["node"].startswith("contracts.1") for d in node["items"]))
        _, by_id = self.call("/api/catalog/documents?q=2703")
        self.assertEqual(by_id["items"][0]["id"], "2703")

    # --- studiya ---
    def test_template_and_preview_escapes_html(self):
        status, data = self.call("/api/templates/2703")
        self.assertEqual(status, 200)
        tpl = data["template"]
        self.assertGreaterEqual(len(tpl["fields"]), 20)
        self.assertEqual({r["id"] for r in tpl["roles"]}, {"landlord", "tenant"})
        _, prev = self.call("/api/templates/2703/preview", "POST", {"answers": {"6": "<script>x</script>"}})
        self.assertNotIn("<script>", prev["html"])
        self.assertIn('data-field="6"', prev["html"])
        self.assertLess(prev["progress"]["percent"], 100)

    def test_generic_preview_without_answers(self):
        status, prev = self.call("/api/templates/100/preview", "POST", {"answers": {}})
        self.assertEqual(status, 200)
        self.assertIn("v-empty", prev["html"])

    def test_missing_template(self):
        self.assertEqual(self.call("/api/templates/99999999")[0], 404)
        self.assertEqual(self.call("/api/templates/abc")[0], 404)

    def test_autofill_from_text(self):
        status, data = self.call("/api/templates/2703/autofill", "POST", {"role": "tenant", "text": REQUISITES})
        self.assertEqual(status, 200)
        self.assertEqual(data["answers"].get("19"), "309876543")
        self.assertEqual(self.call("/api/templates/2703/autofill", "POST", {"role": "x", "text": "a"})[0], 422)

    def test_generate_flow_billing_and_archive(self):
        _, data = self.call("/api/templates/2703")
        answers = sample_answers(data["template"])
        status, bad = self.call("/api/templates/2703/generate", "POST", {"answers": {}})
        self.assertEqual(status, 422)
        self.assertTrue(bad["fields"])
        _, me = self.call("/api/me")
        free_before = me["wallet"]["free_left"]
        status, gen = self.call("/api/templates/2703/generate", "POST", {"answers": answers, "request_key": "testkey0001"})
        self.assertEqual(status, 201, gen)
        self.assertEqual(gen["wallet"]["free_left"], free_before - 1)
        # bir xil kalit — ikkinchi marta yechilmaydi
        _, again = self.call("/api/templates/2703/generate", "POST", {"answers": answers, "request_key": "testkey0001"})
        self.assertEqual(again["document"]["seq"], gen["document"]["seq"])
        self.assertEqual(again["wallet"]["free_left"], free_before - 1)
        status, raw = self.call(gen["download_url"])
        self.assertEqual(status, 200)
        self.assertEqual(raw[:4], b"PK\x03\x04")
        _, arch = self.call("/api/archive")
        self.assertTrue(any(d["seq"] == gen["document"]["seq"] for d in arch["documents"]))
        _, detail = self.call(f"/api/archive/{gen['document']['seq']}")
        self.assertEqual(detail["document"]["answers"]["6"], answers["6"])

    def test_failed_render_releases_reservation(self):
        _, me = self.call("/api/me")
        free = me["wallet"]["free_left"]
        studio = self.container.studio
        template = studio._templates.get("2703")
        original = template.render_docx
        template.render_docx = lambda answers: (_ for _ in ()).throw(ValueError("sinov xatosi"))
        try:
            answers = sample_answers(studio.describe("2703"))
            status, _ = self.call("/api/templates/2703/generate", "POST", {"answers": answers})
            self.assertEqual(status, 422)
        finally:
            template.render_docx = original
        _, me = self.call("/api/me")
        self.assertEqual(me["wallet"]["free_left"], free)

    # --- firmalar, rekvizitlar, hamyon ---
    def test_company_crud_and_validation(self):
        status, err = self.call("/api/companies", "POST", {"name": "X", "stir": "12"})
        self.assertEqual(status, 422)
        self.assertIn("stir", err["fields"])
        payload = {"name": "«TEST» MChJ", "stir": "309876543", "account": "20208000900123456789", "mfo": "00423"}
        status, created = self.call("/api/companies", "POST", payload)
        self.assertEqual(status, 201)
        cid = created["company"]["id"]
        status, updated = self.call(f"/api/companies/{cid}", "PUT", {**payload, "director": "Aliyev Vali"})
        self.assertEqual(updated["company"]["director"], "Aliyev Vali")
        _, fill = self.call("/api/templates/2703/autofill", "POST", {"role": "landlord", "company_id": cid})
        self.assertEqual(fill["answers"].get("10"), "309876543")
        self.assertEqual(self.call(f"/api/companies/{cid}", "DELETE")[0], 200)
        self.assertEqual(self.call(f"/api/companies/{cid}", "DELETE")[0], 404)

    def test_parse_requisites(self):
        status, data = self.call("/api/requisites/parse", "POST", {"text": REQUISITES})
        self.assertEqual(status, 200)
        self.assertEqual(data["company"]["stir"], "309876543")
        self.assertEqual(data["company"]["mfo"], "00423")
        self.assertEqual(self.call("/api/requisites/parse", "POST", {"text": ""})[0], 422)

    def test_wallet_topup_uses_ledger(self):
        _, before = self.call("/api/wallet")
        status, data = self.call("/api/wallet/topup", "POST", {"amount": 10000})
        self.assertEqual(status, 200)
        self.assertEqual(data["wallet"]["balance"], before["wallet"]["balance"] + 10000)
        _, after = self.call("/api/wallet")
        self.assertEqual(after["ledger"][0]["kind"], "topup")
        self.assertEqual(self.call("/api/wallet/topup", "POST", {"amount": 7})[0], 422)

    def test_bad_json(self):
        req = urllib.request.Request(self.base + "/api/requisites/parse", data=b"{bad", method="POST")
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(req)
        self.assertEqual(ctx.exception.code, 400)


class TelegramAuthTest(unittest.TestCase):
    """Ko‘p foydalanuvchili rejim: Telegram orqali kirish, sessiyalar, ruxsatlar."""

    OWNER, OTHER, LEGACY = 5001, 5002, 4242

    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="ihujjat-auth-"))
        (cls.tmp / "dist").mkdir()
        settings = load_settings().with_overrides(runtime_dir=cls.tmp / "runtime", static_dir=cls.tmp / "dist",
                                                  user_id=cls.LEGACY, auth_mode="telegram", bot_username="test_bot",
                                                  demo_topup=True, bot_token="")
        cls.container = build_container(settings)
        conn = cls.container.account._uow().connection
        with conn:
            conn.execute("INSERT OR REPLACE INTO access_settings VALUES ('owner_id', ?)", (str(cls.OWNER),))
            conn.execute("INSERT INTO companies VALUES ('legacy1', ?, ?)", (cls.LEGACY, json.dumps({"name": "Eski", "stir": "123456789"})))
        cls.server = create_server(cls.container.router(), settings.static_dir, "127.0.0.1", 0, cls.container.auth.resolve)
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def call(self, path, method="GET", data=None, cookie=""):
        body = json.dumps(data).encode() if data is not None else None
        headers = {"Content-Type": "application/json", "User-Agent": "Mozilla/5.0 (Windows NT 10.0) Chrome/130"}
        if cookie:
            headers["Cookie"] = cookie
        req = urllib.request.Request(self.base + path, data=body, method=method, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                return resp.status, json.loads(resp.read() or b"{}"), resp.headers
        except urllib.error.HTTPError as error:
            return error.code, json.loads(error.read() or b"{}"), error.headers

    def login(self, user_id: int, name: str) -> str:
        from ihujjat.infrastructure.auth_store import confirm_login
        _, start, _ = self.call("/api/auth/telegram/start", "POST", {})
        self.assertTrue(start["link"].startswith("https://t.me/test_bot?start=weblogin_"))
        _, pending, _ = self.call(f"/api/auth/telegram/poll?nonce={start['nonce']}")
        self.assertEqual(pending["state"], "pending")
        self.assertTrue(confirm_login(self.container.account._uow().connection, start["nonce"], user_id, name))
        _, done, headers = self.call(f"/api/auth/telegram/poll?nonce={start['nonce']}")
        self.assertEqual(done["state"], "confirmed")
        cookie = headers["Set-Cookie"].split(";")[0]
        self.assertIn("HttpOnly", headers["Set-Cookie"])
        _, again, _ = self.call(f"/api/auth/telegram/poll?nonce={start['nonce']}")
        self.assertEqual(again["state"], "expired")  # nonce bir martalik
        return cookie

    def test_guest_can_browse_but_not_generate(self):
        self.assertTrue(self.call("/api/me")[1]["guest"])
        self.assertEqual(self.call("/api/catalog/documents?q=ijara")[0], 200)
        self.assertEqual(self.call("/api/templates/2703/preview", "POST", {"answers": {}})[0], 200)
        for path, method in [("/api/companies", "GET"), ("/api/archive", "GET"), ("/api/wallet", "GET"),
                             ("/api/templates/2703/generate", "POST")]:
            self.assertEqual(self.call(path, method, {} if method == "POST" else None)[0], 401, path)

    def test_users_are_isolated_and_owner_adopts_legacy(self):
        owner = self.login(self.OWNER, "Ega")
        other = self.login(self.OTHER, "Boshqa")
        _, me, _ = self.call("/api/me", cookie=owner)
        self.assertTrue(me["is_owner"])
        _, mine, _ = self.call("/api/companies", cookie=owner)
        self.assertIn("legacy1", [c["id"] for c in mine["companies"]])  # eski veb-ma'lumot egaga o‘tdi
        _, theirs, _ = self.call("/api/companies", cookie=other)
        self.assertEqual(theirs["companies"], [])
        self.assertEqual(self.call("/api/companies/legacy1", "DELETE", cookie=other)[0], 404)
        # test to‘ldirish faqat egasiga
        self.assertEqual(self.call("/api/wallet/topup", "POST", {"amount": 5000}, cookie=other)[0], 400)
        self.assertEqual(self.call("/api/wallet/topup", "POST", {"amount": 5000}, cookie=owner)[0], 200)
        self.call("/api/auth/logout", "POST", {}, cookie=other)
        self.assertTrue(self.call("/api/me", cookie=other)[1]["guest"])

    def test_bot_hook_requires_explicit_confirmation(self):
        from ihujjat.infrastructure import telegram_login
        _, start, _ = self.call("/api/auth/telegram/start", "POST", {})
        conn = self.container.account._uow().connection
        sent = []

        class FakeBot:
            companies = type("C", (), {"db": conn})()
            privacy = type("P", (), {"valid": staticmethod(lambda uid: True)})()
            def api(self, method, **payload):
                sent.append((method, payload))
            def handle(self, update):
                sent.append(("original", update))

        telegram_login.install(type("M", (), {"Bot": FakeBot}))
        bot = FakeBot()
        user = {"id": 7001, "first_name": "Ali"}
        bot.handle({"message": {"text": f"/start weblogin_{start['nonce']}", "from": user, "chat": {"id": 7001, "type": "private"}}})
        self.assertIn(start["code"], sent[-1][1]["text"])  # kod va brauzer ko‘rsatiladi
        self.assertIn("Chrome", sent[-1][1]["text"])
        self.assertEqual(self.call(f"/api/auth/telegram/poll?nonce={start['nonce']}")[1]["state"], "pending")
        bot.handle({"callback_query": {"id": "1", "data": f"wl:ok:{start['nonce']}", "from": user,
                                       "message": {"message_id": 3, "chat": {"id": 7001}}}})
        _, done, _ = self.call(f"/api/auth/telegram/poll?nonce={start['nonce']}")
        self.assertEqual((done["state"], done["user"]["id"]), ("confirmed", 7001))
        bot.handle({"message": {"text": "/start", "from": user, "chat": {"id": 7001, "type": "private"}}})
        self.assertEqual(sent[-1][0], "original")  # oddiy buyruqlar botga o‘tadi

    def test_login_rate_limited(self):
        try:
            statuses = [self.call("/api/auth/telegram/start", "POST", {})[0] for _ in range(12)]
            self.assertIn(429, statuses)
        finally:
            self.container.auth._start_limit._hits.clear()


class SupervisorTest(unittest.TestCase):
    def test_pid_alive_does_not_kill(self):
        import os
        from ihujjat.ops.supervisor import pid_alive
        self.assertTrue(pid_alive(os.getpid()))
        self.assertTrue(pid_alive(os.getpid()))  # Windows'da eski kod bu yerda jarayonni o‘ldirardi
        self.assertFalse(pid_alive(0))


if __name__ == "__main__":
    unittest.main()
