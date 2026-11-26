"""Botga ulanadigan ilgak: saytga Telegram orqali kirishni tasdiqlash.

1) Foydalanuvchi saytda tugmani bosadi → `/start weblogin_<nonce>` bilan botga keladi.
2) Bot brauzer tavsifi va saytdagi kodni ko‘rsatib, «Ha, men kiryapman» tugmasini so‘raydi
   (fishingdan himoya: birov yuborgan havolani bosib qo‘yish sessiyani avtomatik bermaydi).
3) Tasdiqlangach, sayt sessiya ochadi.

Bot kodi (server-package/app/bot.py) o‘zgartirilmaydi — Bot.handle tashqaridan o‘raladi.
Maxfiylik siyosatiga rozilik bermagan foydalanuvchi avval botning odatiy /start oqimiga yo‘naltiriladi.
"""
from __future__ import annotations

import re

START = re.compile(r"^/start(?:@\w+)?\s+weblogin_([A-Za-z0-9_-]{16,64})$")
CALLBACK = re.compile(r"^wl:(ok|no):([A-Za-z0-9_-]{16,64})$")


def _name(sender: dict) -> str:
    return " ".join(filter(None, [sender.get("first_name"), sender.get("last_name")])) or sender.get("username") or "Foydalanuvchi"


def install(bot_module) -> None:
    from .auth_store import confirm_login, login_info

    original = bot_module.Bot.handle
    if getattr(original, "_ihujjat_login", False):
        return

    def ask(self, update, message, nonce):
        sender = message.get("from") or {}
        user_id = int(sender["id"])
        privacy = getattr(self, "privacy", None)
        if privacy is not None and not privacy.valid(user_id):
            self.api("sendMessage", chat_id=user_id,
                     text="🔐 Saytga kirishdan oldin foydalanish shartlari va maxfiylik siyosatiga rozilik bering. "
                          "Keyin saytdagi «Telegram orqali kirish» tugmasini qayta bosing.")
            return original(self, {**update, "message": {**message, "text": "/start"}})
        info = login_info(self.companies.db, nonce)
        if not info:
            return self.api("sendMessage", chat_id=user_id, text="⌛ Kirish havolasi eskirgan yoki ishlatilgan. Saytda tugmani qayta bosing.")
        code, agent = info
        self.api("sendMessage", chat_id=user_id,
                 text=(f"🌐 iHujjat saytiga kirish so‘rovi\n\nKod: {code}\nBrauzer: {agent or 'nomaʼlum'}\n\n"
                       "Kod saytdagi bilan bir xil bo‘lsa va hozir aynan SIZ kirayotgan bo‘lsangiz, tasdiqlang. "
                       "Birov yuborgan havola bo‘lsa — «Yo‘q» ni bosing."),
                 reply_markup={"inline_keyboard": [[{"text": "✅ Ha, men kiryapman", "callback_data": f"wl:ok:{nonce}"},
                                                    {"text": "✖️ Yo‘q", "callback_data": f"wl:no:{nonce}"}]]})

    def answer(self, callback, action, nonce):
        sender = callback.get("from") or {}
        message = callback.get("message") or {}
        self.api("answerCallbackQuery", callback_query_id=callback["id"])
        if action == "ok":
            ok = confirm_login(self.companies.db, nonce, int(sender["id"]), _name(sender))
            text = "✅ Kirish tasdiqlandi. Brauzerga qayting — sahifa o‘zi yangilanadi." if ok else "⌛ Havola eskirgan. Saytda qayta urinib ko‘ring."
        else:
            text = "✖️ Kirish rad etildi. Hisobingiz xavfsiz."
        if message.get("message_id"):
            self.api("editMessageText", chat_id=message["chat"]["id"], message_id=message["message_id"], text=text)

    def handle(self, update):
        message = update.get("message") or {}
        match = START.match((message.get("text") or "").strip())
        if match and (message.get("from") or {}).get("id") and message.get("chat", {}).get("type") == "private":
            return ask(self, update, message, match[1])
        callback = update.get("callback_query") or {}
        match = CALLBACK.match(callback.get("data") or "")
        if match and (callback.get("from") or {}).get("id"):
            return answer(self, callback, match[1], match[2])
        return original(self, update)

    handle._ihujjat_login = True
    bot_module.Bot.handle = handle
