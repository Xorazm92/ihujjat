"""Bot imkoniyatlarining vebdagi to‘liq nusxasi: profil, maxfiylik, maxsus bo‘lim,
admin shablonlari, boshqaruv paneli huquqlari, ommaviy xabar, arxiv kanali, CSRF.

Hammasi vaqtinchalik bazada; maxsus shartnoma dvigateli nusxasi bilan (asl raqamlash
bazasiga tegilmaydi). Telegram'ga hech qanday so‘rov yuborilmaydi.
"""
from __future__ import annotations

import base64
import json
import secrets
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
sys.path.insert(0, str(Path(__file__).resolve().parent))

import test_platform as base  # noqa: E402
from ihujjat.bootstrap import build_container  # noqa: E402
from ihujjat.config import load_settings  # noqa: E402
from ihujjat.interfaces.http.server import create_server  # noqa: E402

ENGINE = ROOT / "server-package" / "runtime" / "special-engine"
SAMPLE = ROOT / "server-package" / "app" / "Admin_shablon_namunasi.docx"


class FeaturesTest(unittest.TestCase):
    OWNER, ADMIN, USER = 6001, 6002, 6003

    call = base.TelegramAuthTest.call
    login = base.TelegramAuthTest.login

    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="ihujjat-features-"))
        runtime = cls.tmp / "runtime"
        runtime.mkdir()
        (cls.tmp / "dist").mkdir()
        if ENGINE.is_dir():
            shutil.copytree(ENGINE, runtime / "special-engine")
            (runtime / "special-config.json").write_text(json.dumps(
                {"engine_root": "special-engine", "db_path": "special-numbering.sqlite3"}), encoding="utf8")
        settings = load_settings().with_overrides(runtime_dir=runtime, static_dir=cls.tmp / "dist",
                                                  user_id=4343, auth_mode="telegram", bot_username="test_bot",
                                                  bot_token="")
        cls.container = build_container(settings)
        conn = cls.container.account._uow().connection
        with conn:
            conn.execute("INSERT OR REPLACE INTO access_settings VALUES ('owner_id', ?)", (str(cls.OWNER),))
        cls.server = create_server(cls.container.router(), settings.static_dir, "127.0.0.1", 0, cls.container.auth.resolve)
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        self = cls("test_profile")  # yordamchi nusxa (ishga tushirilmaydi)
        cls.owner = self.login(cls.OWNER, "Ega")
        cls.admin = self.login(cls.ADMIN, "Admin")
        cls.user = self.login(cls.USER, "Mijoz")

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        shutil.rmtree(cls.tmp, ignore_errors=True)

    # --- profil ---
    def test_profile(self):
        status, data, _ = self.call("/api/profile", "PUT", {"name": "Ali Valiyev", "phone": "abc"}, cookie=self.user)
        self.assertEqual(status, 422)
        self.assertIn("phone", data["fields"])
        status, data, _ = self.call("/api/profile", "PUT", {"name": "Ali Valiyev", "phone": "+998 90 123 45 67",
                                                            "about": "Buxgalter"}, cookie=self.user)
        self.assertEqual(status, 200)
        self.assertEqual(data["profile"]["phone"], "+998 90 123 45 67")
        _, me, _ = self.call("/api/me", cookie=self.user)
        self.assertEqual((me["display_name"], me["role"]), ("Ali Valiyev", "user"))
        self.assertFalse(me["permissions"]["admin"])

    # --- huquqlar ---
    def test_admin_permissions_enforced(self):
        for path in ("/api/admin/overview", "/api/admin/admins", "/api/admin/users", "/api/admin/broadcasts",
                     "/api/admin/special", "/api/admin/archive", "/api/admin/privacy", "/api/admin/templates"):
            self.assertEqual(self.call(path, cookie=self.user)[0], 403, path)
            self.assertEqual(self.call(path)[0], 401, path)
        status, overview, _ = self.call("/api/admin/overview", cookie=self.owner)
        self.assertEqual(status, 200)
        self.assertTrue(overview["permissions"]["owner"])
        # owner admin qo‘shadi -> admin statistikani ko‘radi, lekin owner bo‘limlarini emas
        self.assertEqual(self.call("/api/admin/admins", "POST", {"user_id": self.ADMIN}, cookie=self.owner)[0], 201)
        self.assertEqual(self.call("/api/admin/overview", cookie=self.admin)[0], 200)
        self.assertEqual(self.call("/api/admin/admins", cookie=self.admin)[0], 403)
        self.assertEqual(self.call("/api/admin/credit", "POST", {"user_id": self.USER, "amount": 5000, "note": "x"},
                                   cookie=self.admin)[0], 403)
        # owner balans huquqini beradi -> admin to‘ldira oladi
        status, admins, _ = self.call(f"/api/admin/admins/{self.ADMIN}", "PUT", {"credit": True}, cookie=self.owner)
        self.assertEqual(status, 200)
        self.assertTrue(admins["items"][0]["credit"])
        key = secrets.token_hex(8)
        status, credit, _ = self.call("/api/admin/credit", "POST", {"user_id": self.USER, "amount": 5000,
                                                                     "note": "Click #123", "key": key}, cookie=self.admin)
        self.assertEqual((status, credit["created"]), (201, True))
        again = self.call("/api/admin/credit", "POST", {"user_id": self.USER, "amount": 5000, "note": "Click #123",
                                                         "key": key}, cookie=self.admin)[1]
        self.assertFalse(again["created"])  # takroriy bosish ikki marta yozmaydi
        _, wallet, _ = self.call("/api/wallet", cookie=self.user)
        self.assertEqual(wallet["wallet"]["balance"], 5000)
        self.assertEqual(self.call("/api/admin/credit", "POST", {"user_id": 999999, "amount": 10, "note": "x"},
                                   cookie=self.owner)[0], 404)
        users = self.call("/api/admin/users?q=Mijoz", cookie=self.owner)[1]
        self.assertEqual([u["id"] for u in users["items"]], [self.USER])
        # adminni olib tashlash barcha operator huquqlarini ham olib tashlaydi
        self.assertEqual(self.call(f"/api/admin/admins/{self.ADMIN}", "DELETE", cookie=self.owner)[0], 200)
        self.assertEqual(self.call("/api/admin/overview", cookie=self.admin)[0], 403)

    # --- ommaviy xabar ---
    def test_broadcast_queue(self):
        self.assertEqual(self.call("/api/admin/broadcasts", "POST", {"text": "Salom", "key": "short"},
                                   cookie=self.owner)[0], 422)
        key = secrets.token_hex(12)
        status, data, _ = self.call("/api/admin/broadcasts", "POST", {"text": "Yangi shablonlar qo‘shildi!", "key": key},
                                    cookie=self.owner)
        self.assertEqual(status, 201)
        self.assertGreaterEqual(data["recipients"], 3)
        self.call("/api/admin/broadcasts", "POST", {"text": "Yangi shablonlar qo‘shildi!", "key": key}, cookie=self.owner)
        job = next(i for i in data["items"] if i["id"] == "web" + key)
        self.assertEqual(job["counts"].get("pending"), data["recipients"])  # bot jarayoni yuboradi
        listing = self.call("/api/admin/broadcasts", cookie=self.owner)[1]
        self.assertEqual(sum(1 for i in listing["items"] if i["id"] == "web" + key), 1)

    # --- admin shablonlari ---
    @unittest.skipUnless(SAMPLE.is_file(), "namuna fayl yo‘q")
    def test_custom_template_lifecycle(self):
        docx = base64.b64encode(SAMPLE.read_bytes()).decode()
        self.call("/api/admin/admins", "POST", {"user_id": self.ADMIN}, cookie=self.owner)
        status, analysis, _ = self.call("/api/admin/templates/analyze", "POST", {"docx": docx}, cookie=self.admin)
        self.assertEqual(status, 200)
        self.assertEqual(len(analysis["fields"]), 14)
        bad = base64.b64encode(b"not a docx").decode()
        self.assertEqual(self.call("/api/admin/templates/analyze", "POST", {"docx": bad}, cookie=self.admin)[0], 422)
        _, listing, _ = self.call("/api/admin/templates", cookie=self.admin)
        node = next(n["id"] for n in listing["nodes"] if n["id"].startswith("contracts."))
        self.assertEqual(self.call("/api/admin/templates", "POST", {"title": "Sinov", "node": "contracts", "docx": docx},
                                   cookie=self.admin)[0], 422)  # oxirgi bo‘lim emas
        status, created, _ = self.call("/api/admin/templates", "POST",
                                       {"title": "Rekvizitlar varaqasi (sinov)", "node": node, "docx": docx}, cookie=self.admin)
        self.assertEqual(status, 201)
        ident = created["id"]
        # katalog va qidiruvda darhol chiqadi, studiyada ishlaydi
        found = self.call("/api/catalog/documents?q=Rekvizitlar%20varaqasi")[1]["items"]
        self.assertIn(ident, [d["id"] for d in found])
        _, tpl, _ = self.call(f"/api/templates/{ident}")
        self.assertEqual(tpl["template"]["kind"], "custom")
        answers = {f["id"]: ({9: "308123456", 5: "01036", 20: "20208000100123456789"}.get(f["digits"], "Sinov MCHJ"))
                   for f in tpl["template"]["fields"] if not f["optional"]}
        status, preview, _ = self.call(f"/api/templates/{ident}/preview", "POST", {"answers": answers})
        self.assertEqual((status, preview["errors"]), (200, {}))
        self.assertIn("Sinov MCHJ", preview["html"])
        status, made, _ = self.call(f"/api/templates/{ident}/generate", "POST", {"answers": answers}, cookie=self.user)
        self.assertEqual(status, 201, made)
        self.call(f"/api/admin/admins/{self.ADMIN}", "DELETE", cookie=self.owner)

    # --- maxsus bo‘lim ---
    @unittest.skipUnless(ENGINE.is_dir(), "maxsus dvigatel yo‘q")
    def test_special_section_flow(self):
        user = self.login(7007, "Hamkor")
        self.assertEqual(self.call("/api/special", cookie=user)[1]["state"], "none")
        self.assertEqual(self.call("/api/templates/sp_r", cookie=user)[0], 403)
        self.assertEqual(self.call("/api/templates/sp_r")[0], 401)
        status, data, _ = self.call("/api/special/request", "POST", {}, cookie=user)
        self.assertEqual((status, data["state"]), (200, "pending"))
        pending = self.call("/api/admin/special", cookie=self.owner)[1]["items"]
        self.assertEqual(pending[0], {"id": 7007, "state": "pending", "name": "Hamkor"})
        self.assertEqual(self.call("/api/admin/special/7007", "PUT", {"state": "approved"}, cookie=self.owner)[0], 200)
        special = self.call("/api/special", cookie=user)[1]
        self.assertTrue(special["allowed"])
        self.assertEqual([t["id"] for t in special["templates"]], ["sp_r", "sp_o"])
        _, tpl, _ = self.call("/api/templates/sp_r", cookie=user)
        tpl = tpl["template"]
        self.assertEqual(tpl["kind"], "special")
        self.assertTrue(tpl["issuers"])
        answers = {"name": "«ALFA» MCHJ", "inn": "308123456", "address": "Toshkent sh., Yunusobod t.",
                   "tariff": "standart", "amount": "1500000", "start": "01.01.2027", "end": "31.12.2027",
                   "contract_date": "20.12.2026"}
        status, made, _ = self.call("/api/templates/sp_r/generate", "POST", {"answers": answers}, cookie=user)
        self.assertEqual(status, 422)
        self.assertIn("issuer", made["fields"])
        bad = dict(answers, end="01.12.2026")
        status, made, _ = self.call("/api/templates/sp_r/generate", "POST",
                                    {"answers": bad, "issuer": tpl["issuers"][0]["id"]}, cookie=user)
        self.assertEqual(status, 422)
        self.assertIn("end", made["fields"])  # sanalar tartibi
        before = self.call("/api/wallet", cookie=user)[1]["wallet"]
        status, made, _ = self.call("/api/templates/sp_r/generate", "POST",
                                    {"answers": answers, "issuer": tpl["issuers"][0]["id"]}, cookie=user)
        self.assertEqual(status, 201, made)
        self.assertEqual(made["charge"], "special")
        self.assertEqual(made["wallet"]["free_left"], before["free_left"])  # maxsus — bepul
        self.assertEqual(self.call("/api/special", cookie=user)[1]["documents"], 1)
        # ruxsat olib tashlansa — darhol yopiladi
        self.call("/api/admin/special/7007", "PUT", {"state": "revoked"}, cookie=self.owner)
        self.assertEqual(self.call("/api/templates/sp_r", cookie=user)[0], 403)

    # --- maxfiylik ---
    def test_privacy_withdraw_blocks_new_processing(self):
        from ihujjat.infrastructure.platform import LegacyPlatform as legacy
        original = legacy.privacy_config
        legacy.privacy_config = lambda self: {"enabled": True, "operator_name": "Sinov", "contact": "@sinov",
                                              "retention_days": 90}
        try:
            user = self.login(7008, "Rozi")
            conn = self.container.account._uow().connection
            platform = self.container.account._uow().platform
            platform.__dict__.pop("privacy", None)
            p = platform.privacy
            with conn:
                conn.execute("INSERT OR REPLACE INTO privacy_consents VALUES (?,?,?,?,NULL)",
                             (7008, p.version, p.digest, "2026-11-19T00:00:00+00:00"))
            info = self.call("/api/privacy", cookie=user)[1]
            self.assertTrue(info["enabled"] and info["valid"])
            company = {"name": "«BETA» MCHJ", "stir": "308123457"}
            self.assertEqual(self.call("/api/companies", "POST", company, cookie=user)[0], 201)
            self.assertEqual(self.call("/api/privacy/requests", "POST", {"kind": "nope"}, cookie=user)[0], 422)
            status, done, _ = self.call("/api/privacy/requests", "POST", {"kind": "withdraw"}, cookie=user)
            self.assertEqual(status, 201)
            self.assertFalse(done["valid"])
            self.assertEqual(done["requests"][0]["kind"], "withdraw")
            status, error, _ = self.call("/api/companies", "POST", company, cookie=user)
            self.assertEqual((status, error["code"]), (403, "consent_required"))
            self.assertEqual(self.call("/api/templates/2703/generate", "POST", {"answers": {}}, cookie=user)[0], 403)
            self.assertEqual(self.call("/api/companies", cookie=user)[0], 200)  # o‘qish mumkin
            listing = self.call("/api/admin/privacy", cookie=self.owner)[1]["items"]
            ident = next(i["id"] for i in listing if i["user_id"] == 7008)
            self.assertEqual(self.call(f"/api/admin/privacy/{ident}", "PUT", {"state": "done"}, cookie=self.owner)[0], 200)
        finally:
            legacy.privacy_config = original

    # --- arxiv kanali (owner) ---
    def test_archive_admin_without_telegram(self):
        status, data, _ = self.call("/api/admin/archive", cookie=self.owner)
        self.assertEqual(status, 200)
        self.assertFalse(data["telegram"])
        self.assertEqual(self.call("/api/admin/archive/check", "POST", {"target": "@kanal"}, cookie=self.owner)[0], 400)
        self.assertEqual(self.call("/api/archive/1/telegram", "POST", {}, cookie=self.user)[0], 404)  # begona hujjat — egalik birinchi

    # --- CSRF ---
    def test_cross_site_writes_rejected(self):
        req = urllib.request.Request(self.base + "/api/profile", data=b"{}", method="PUT",
                                     headers={"Content-Type": "application/json", "Cookie": self.user,
                                              "Origin": "https://evil.example"})
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(req)
        self.assertEqual(ctx.exception.code, 403)


if __name__ == "__main__":
    unittest.main()
