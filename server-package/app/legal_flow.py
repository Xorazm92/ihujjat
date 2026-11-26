"""Ko‘p shartnomali adapter: bir chatda bir faol savol-javob."""
from lease import LeaseFlow
from template_engine import TemplateSpec
import time


class LegalFlow:
    def __init__(self, bot):
        self.bot = bot
        self.active = {}

    def handle(self, update):
        callback = update.get("callback_query")
        message = callback.get("message", {}) if callback else update.get("message", {})
        chat_id = message.get("chat", {}).get("id")
        data = callback.get("data", "") if callback else ""
        for key in list(self.active):
            flow = self.active[key]
            for ident in list(flow.sessions):
                if flow.sessions[ident]['expires'] < time.time():
                    del flow.sessions[ident]
            if not flow.sessions:
                del self.active[key]
        flow = self.active.get(chat_id)
        if flow:
            consumed = flow.handle(update)
            if not flow.sessions:
                self.active.pop(chat_id, None)
            return consumed
        if data.startswith("doc:start:"):
            try:
                ident=data.split(':')[-1]
                from accounts import identity
                spec = self.bot.mini.spec(ident,identity(update))
            except (ValueError, FileNotFoundError,PermissionError):
                self.bot.api('sendMessage',chat_id=chat_id,text='Hujjat topilmadi yoki kirish ruxsati yo‘q.')
                return True
            if not spec.ready:
                self.bot.api("sendMessage", chat_id=chat_id, text="Bu shartnomaning maxsus shartlari hali moslashtirilmagan.")
                return True
            flow = LeaseFlow(self.bot, spec)
            consumed = flow.handle(update)
            if flow.sessions:
                self.active[chat_id] = flow
            return consumed
        if data.startswith("doc:"):
            self.bot.api("sendMessage", chat_id=chat_id, text="Bu tugma eskirgan. Shartnomani qayta tanlang.")
            return True
        return False
