"""Offline tekshiruvlar: Telegramga so‘rov yubormaydi."""
import io
import re
import unittest
import zipfile
from bot import Bot
from companies import CompanyStore
from lease import FIELDS, NUMERIC, OPTIONAL, TEMPLATE, full_answers, make_docx, validate


def sample_answers():
    data = {f["id"]: "Тест маълумот" for f in FIELDS}
    data.update({"2": "14.10.2026", "3": "TEST-001", "4": "Тошкент шаҳри",
                 "6": "ТЕСТ ШИРКАТ", "7": "Тест Раис", "15": "ТЕСТ ИЖАРАЧИ МЧЖ", "16": "Тест Директор",
                 "25": "120,5", "26": "01.11.2026 дан 31.10.2027 гача",
                 "27": "омбор сифатида фойдаланиш", "28": "5000000", "29": "10", "30": "kiradi"})
    for field_id, length in NUMERIC.items():
        data[field_id] = "1" * length
    for field_id in OPTIONAL:
        data[field_id] = "-"
    return data


class FakeBot(Bot):
    def __init__(self):
        super().__init__("OFFLINE", company_store=CompanyStore(':memory:'))
        self.calls = []
        self.documents = []

    def api(self, method, **payload):
        self.calls.append((method, payload))
        return True

    def send_document(self, chat_id, data, filename, caption=None):
        self.documents.append((chat_id, data, filename))
        return {'message_id':len(self.documents),'document':{'file_id':'OFFLINE_'+str(len(self.documents))}}

    def message(self, text, chat=1, kind="private"):
        self.handle({"message": {"from":{"id":chat},"chat": {"id": chat, "type": kind}, "text": text}})

    def callback(self, data, chat=1, kind="private"):
        self.handle({"callback_query": {"id": "test", "data": data,"from":{"id":chat},
                    "message": {"chat": {"id": chat, "type": kind}, "message_id": 1, "text": "old"}}})


class Tests(unittest.TestCase):
    def test_validation(self):
        for field_id, value in [("2", "31.02.2026"), ("10", "123"), ("9", "1e20"), ("25", "0"),
                                ("28", "-10"), ("29", "32"), ("30", "ha"), ("4", "a\nb")]:
            with self.subTest(field=field_id), self.assertRaises(ValueError):
                validate(field_id, value)
        self.assertEqual(validate("11", "00123"), "00123")
        self.assertEqual(validate("25", "12.5"), "12,5")

    def test_all_source_placeholders(self):
        values = full_answers(sample_answers())
        self.assertEqual(len(values), 30)
        self.assertEqual(values["13"], values["7"])
        self.assertEqual(values["22"], values["16"])
        placeholders = set(re.findall(r"\{\{(\d+)\}\}", str(TEMPLATE["blocks"])))
        self.assertEqual(placeholders, set(values))
        data = make_docx(sample_answers())
        xml = zipfile.ZipFile(io.BytesIO(data)).read("word/document.xml").decode()
        self.assertNotIn("{{", xml)
        self.assertIn("ТЕСТ ШИРКАТ", xml)
        self.assertIn("6.6.", xml)
        self.assertIn("2.6.", xml)  # Source numbering is preserved.
        self.assertIn("0,4", xml)

    def test_flow_review_edit_confirm_and_stale_button(self):
        bot = FakeBot()
        bot.callback("lease:start")
        session = bot.lease.sessions[1]
        stale = bot.lease.action(session, "back")
        answers = sample_answers()
        bot.message("31.02.2026")
        self.assertEqual(session["index"], 0)
        for field in FIELDS:
            bot.message(answers[field["id"]])
        self.assertEqual(session["mode"], "review")
        self.assertFalse(bot.documents)
        bot.callback(stale)
        self.assertEqual(session["mode"], "review")
        bot.callback(bot.lease.action(session, "edit"))
        bot.message("3")
        bot.message("Самарқанд шаҳри")
        self.assertEqual(session["answers"]["4"], "Самарқанд шаҳри")
        confirm = bot.lease.action(session, "generate")
        bot.callback(confirm)
        self.assertEqual(len(bot.documents), 1)
        bot.callback(confirm)
        self.assertEqual(len(bot.documents), 1)
        self.assertNotIn(1, bot.lease.sessions)
        for method, payload in bot.calls:
            if "text" in payload:
                self.assertLessEqual(len(payload["text"]), 4096)

    def test_private_isolation_cancel_and_missing_answers(self):
        bot = FakeBot()
        bot.callback("lease:start", kind="group")
        self.assertFalse(bot.lease.sessions)
        bot.callback("lease:start")
        bot.callback("lease:start", chat=2)
        bot.message("14.10.2026")
        self.assertEqual(bot.lease.sessions[2]["answers"], {})
        bot.message("/cancel")
        self.assertNotIn(1, bot.lease.sessions)
        self.assertIn(2, bot.lease.sessions)
        with self.assertRaises(ValueError):
            make_docx({})

    def test_back_skip_expiry_and_long_review(self):
        bot = FakeBot()
        bot.callback("lease:start")
        session = bot.lease.sessions[1]
        bot.message("14.10.2026")
        bot.callback(bot.lease.action(session, "back"))
        self.assertEqual(session["index"], 0)
        bot.message("15.10.2026")
        self.assertEqual(session["answers"]["2"], "15.10.2026")
        answers = sample_answers()
        session["answers"] = full_answers(answers)
        session.update(index=24, mode="question")
        bot.lease.question(1, session)
        bot.callback(bot.lease.action(session, "skip"))
        self.assertEqual(session["answers"]["31"], "")
        for field in FIELDS:
            if field["id"] not in NUMERIC and field["id"] not in {"2", "25", "28", "29", "30"}:
                session["answers"][field["id"]] = "А" * 500
        bot.lease.review(1, session)
        texts = [payload["text"] for method, payload in bot.calls if method == "sendMessage"]
        self.assertTrue(all(len(t) < 4096 for t in texts))
        session["expires"] = 0
        bot.callback(bot.lease.action(session, "generate"))
        self.assertNotIn(1, bot.lease.sessions)
        self.assertFalse(bot.documents)


if __name__ == "__main__":
    unittest.main()
