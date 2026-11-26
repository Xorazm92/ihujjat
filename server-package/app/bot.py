"""Telegram hujjat botining birinchi bosqichi. Python 3.10+."""
import json
import os
import time
import urllib.error
import urllib.request
import urllib.parse
import secrets
from functools import lru_cache
import contracts
from pathlib import Path
from display_names import PAGE_SIZE, display_title, number_rows
from companies import CompanyStore
from profile import ProfileFlow
from accounts import AccountStore, AccountFlow, identity
from custom_templates import CustomStore,extend_index,custom_card,MAX_FILE
from template_upload import TemplateUpload
from archive import ArchiveStore, ArchiveService, ArchiveFlow
from billing import BillingStore, BillingFlow
from broadcast import BroadcastFlow
from miniapp import MiniApp
from special import Special
from privacy import Privacy
from search import SearchIndex, SearchFlow
from catalog import build_nodes
from contracts import list_view, contract_view
from lease import LeaseFlow
from legal_flow import LegalFlow
import estate
import auto
import services
import other
import agreements
import deals
import powers
import applications_legal
import applications_individual
import applications_kids
import petitions
import personnel_applications
import notifications
import commands
import acts
import personnel_agreements
import personnel_other
import notarial_inheritance
import notarial_registration
import bulk

SECTIONS = {
    "contracts": "Shartnomalar",
    "applications": "Arizalar",
    "personnel": "Shaxsiy tarkibga oid hujjatlar",
    "notarial": "Notarial tasdiqlanadigan hujjatlar",
    "court": "Sudga oid hujjatlar",
    "corporate": "Korporativ hujjatlar",
}
NODES = build_nodes(SECTIONS)

BOT_COMMANDS=[('start','Asosiy menyu'),('help','Yordam va buyruqlar'),('search','Hujjat qidirish'),('documents','Hujjatlar bo‘limi'),('companies','Firmalarim'),('profile','Profilim'),('history','Hujjatlarim'),('balance','Hisobim'),('check','Shartnomani tekshirish — tez kunda'),('id','Telegram ID'),('cancel','Joriy amalni bekor qilish')]


BOT_COMMANDS += [('privacy','Maxfiylik siyosati'),('terms','Foydalanish shartlari'),('mydata','Ma’lumotlarim haqida'),('delete_data','Ma’lumotlarni o‘chirish uchun murojaat'),('withdraw','Rozilikni qaytarish')]

@lru_cache(maxsize=1)
def search_index():
    collections = [('contracts.0', contracts.DOCUMENTS, lambda ident, number: contracts.contract_view(number))]
    modules = [
        ('contracts.1', estate), ('contracts.2', auto), ('contracts.3', services),
        ('contracts.4', other), ('contracts.5', agreements), ('contracts.6', deals),
        ('contracts.7', powers), ('applications.0', applications_legal),
        ('applications.1', applications_individual), ('applications.2', applications_kids),
        ('applications.3', petitions), ('personnel.0', personnel_applications),
        ('personnel.1', notifications), ('personnel.2', commands), ('personnel.3', acts),
        ('personnel.4', personnel_agreements), ('personnel.5', personnel_other),
        ('notarial.0.0', notarial_inheritance), ('notarial.0.1', notarial_registration),
    ]
    for node, module in modules:
        collections.append((node, module.DOCUMENTS, lambda ident, number, module=module: module.contract_view(ident)))
    for node, section in bulk.SECTIONS.items():
        collections.append((node, section['documents'], lambda ident, number, node=node: bulk.contract_view(node, ident)))
    return SearchIndex(NODES, collections)


def grid(buttons):
    return [buttons[i:i+2] for i in range(0,len(buttons),2)]


def main_menu(is_admin=False,is_owner=False):
    rows=[
        [{"text":"🔎 Qidiruv","callback_data":"search"},{"text":"📂 Hujjatlar","callback_data":"documents"}],
        [{"text":"🏢 Firmalarim","callback_data":"companies"},{"text":"👤 Profil","callback_data":"profile"}],
        [{'text':'📁 Hujjatlarim','callback_data':'history'},{'text':'💳 Hisobim','callback_data':'wallet'}],
        [{'text':'🔍 Shartnomani tekshirish','callback_data':'contract_check'}],
    ]
    privileged=[]
    if is_admin:privileged.append({'text':'🛠 Admin paneli','callback_data':'admin'})
    if is_owner:privileged.append({'text':'👑 Owner paneli','callback_data':'owner'})
    if privileged:rows.append(privileged)
    return {'inline_keyboard':rows}


def documents_menu():
    labels=['📄 Shartnomalar','📝 Arizalar','👥 Shaxsiy tarkib','✍️ Notarial hujjatlar','⚖️ Sud hujjatlari','🏢 Korporativ hujjatlar']
    return ('📂 Hujjatlar\n\nKerakli hujjat turini tanlang:',
            {'inline_keyboard':grid([{'text':label,'callback_data':'section:'+key} for key,label in zip(SECTIONS,labels)])+[[{'text':'🏠 Asosiy menyu','callback_data':'home'}]]})


def back_menu(parent=None):
    return {"inline_keyboard": [[
        {"text": "⬅️ Orqaga", "callback_data": "section:" + parent if parent else "documents"},
        {"text": "🏠 Asosiy menyu", "callback_data": "home"},
    ]]}


def section_view(node_id):
    if node_id in bulk.SECTIONS:
        return bulk.list_view(node_id)
    if node_id == "notarial.0.0":
        return notarial_inheritance.list_view()
    if node_id == "notarial.0.1":
        return notarial_registration.list_view()
    if node_id == "personnel.0":
        return personnel_applications.list_view()
    if node_id == "personnel.1":
        return notifications.list_view()
    if node_id == "personnel.2":
        return commands.list_view()
    if node_id == "personnel.3":
        return acts.list_view()
    if node_id == "personnel.4":
        return personnel_agreements.list_view()
    if node_id == "personnel.5":
        return personnel_other.list_view()
    if node_id == "applications.0":
        return applications_legal.list_view()
    if node_id == "applications.1":
        return applications_individual.list_view()
    if node_id == "applications.2":
        return applications_kids.list_view()
    if node_id == "applications.3":
        return petitions.list_view()
    if node_id == "contracts.0":
        return list_view()
    if node_id == "contracts.1":
        return estate.list_view()
    if node_id == "contracts.2":
        return auto.list_view()
    if node_id == "contracts.3":
        return services.list_view()
    if node_id == "contracts.4":
        return other.list_view()
    if node_id == "contracts.5":
        return agreements.list_view()
    if node_id == "contracts.6":
        return deals.list_view()
    if node_id == "contracts.7":
        return powers.list_view()
    node = NODES[node_id]
    path = []
    current = node_id
    while current is not None:
        path.append(NODES[current]["title"])
        current = NODES[current]["parent"]
    text = " → ".join(reversed(path))
    keyboard = back_menu(node["parent"])
    if node["children"]:
        text += "\n\nIchki bo‘limni tanlang:\n\n"+'\n'.join(f'{i+1}. {NODES[key]["title"]}' for i,key in enumerate(node['children']))
        buttons=[{'text':str(i+1)+'. '+(NODES[key]['title'][:28]+'…' if len(NODES[key]['title'])>28 else NODES[key]['title']), 'callback_data':'section:'+key} for i,key in enumerate(node['children'])]
        keyboard['inline_keyboard']=grid(buttons)+keyboard['inline_keyboard']
    else:
        text += "\n\nBu bo‘limga hujjat namunalari keyingi bosqichda qo‘shiladi."
    return text, keyboard


class Bot:
    def __init__(self, token, company_store=None):
        self.base = "https://api.telegram.org/bot" + token + "/"
        self.file_base='https://api.telegram.org/file/bot'+token+'/'
        self.lease = LeaseFlow(self)
        self.legal = LegalFlow(self)
        self.search = SearchFlow(self, search_index())
        if company_store is None:
            runtime = Path(os.environ.get('BOT_RUNTIME_DIR', Path(__file__).parent/'runtime'))
            runtime.mkdir(parents=True, exist_ok=True)
            company_store = CompanyStore(runtime/'companies.sqlite3')
        self.companies = company_store
        self.profile = ProfileFlow(self, company_store)
        self.accounts=AccountStore(company_store.db)
        self.account=AccountFlow(self,self.accounts)
        self.customs=CustomStore(company_store.db)
        self.upload=TemplateUpload(self)
        self.archive_store=ArchiveStore(company_store.db)
        self.archiver=ArchiveService(self,self.archive_store)
        self.archive=ArchiveFlow(self,self.archive_store)
        self.billing=BillingStore(company_store.db,self.accounts)
        self.wallet=BillingFlow(self)
        self.special=Special(self)
        self.billing.special_allowed=self.special.allowed
        self.broadcast=BroadcastFlow(self)
        self.mini=MiniApp(self)
        self.privacy=Privacy(self)
        self.refresh_custom_search()

    def refresh_custom_search(self):
        self.search.index=extend_index(search_index(),self.customs,NODES)

    def download_docx(self,document):
        info=self.api('getFile',file_id=document['file_id'])
        path=info.get('file_path','')
        if not path or path.startswith('/') or '..' in path.split('/') or '\\' in path:raise ValueError('Telegram fayl manzili noto‘g‘ri.')
        with urllib.request.urlopen(self.file_base+urllib.parse.quote(path,safe='/'),timeout=40) as response:
            data=response.read(MAX_FILE+1)
        if len(data)>MAX_FILE:raise ValueError('Word fayli 5 MB dan oshmasin.')
        return data

    def catalog_view(self,node,page=0):
        entries=[(d,l) for d in self.search.index.documents.values() for l in d['locations'] if l['node']==node]
        count=max(1,(len(entries)+PAGE_SIZE-1)//PAGE_SIZE)
        if not 0<=page<count:raise ValueError('Noto‘g‘ri sahifa')
        current=node;path=[]
        while current is not None:path.append(NODES[current]['title']);current=NODES[current]['parent']
        text=' → '.join(reversed(path))+'\n\n';rows=[]
        for number,(d,l) in enumerate(entries[page*PAGE_SIZE:page*PAGE_SIZE+PAGE_SIZE],page*PAGE_SIZE+1):
            text+=f"{number}. {d['title']}\n\n"
            rows.append({'text':str(number),'callback_data':f"cat:{node}:doc:{d['id']}"})
        keyboard=number_rows(rows)
        text+=f'Jami {len(entries)} ta hujjat · Sahifa {page+1}/{count}.'
        nav=[]
        if page:nav.append({'text':'◀️ Oldingi','callback_data':f'cat:{node}:page:{page-1}'})
        if page+1<count:nav.append({'text':'Keyingi ▶️','callback_data':f'cat:{node}:page:{page+1}'})
        if nav:keyboard.append(nav)
        keyboard+=back_menu(NODES[node]['parent'])['inline_keyboard']
        return text,{'inline_keyboard':keyboard}

    def catalog_card(self,node,ident):
        d=self.search.index.documents.get(ident)
        if not d:raise ValueError('Hujjat topilmadi')
        location=next((l for l in d['locations'] if l['node']==node),None)
        if not location:raise ValueError('Hujjat bo‘limi mos kelmadi')
        text,k=location['view'](ident,location['number'])
        k['inline_keyboard'].insert(0,[{'text':'⬅️ Bo‘limdagi barcha hujjatlar','callback_data':'section:'+node}])
        return text,k

    def send_document(self, chat_id, data, filename, caption=None):
        boundary = secrets.token_hex(16)
        caption_part=(f'--{boundary}\r\nContent-Disposition: form-data; name="caption"\r\n\r\n{caption}\r\n') if caption else ''
        body = (f'--{boundary}\r\nContent-Disposition: form-data; name="chat_id"\r\n\r\n{chat_id}\r\n'+caption_part+
                f'--{boundary}\r\nContent-Disposition: form-data; name="document"; filename="{filename}"\r\n'
                'Content-Type: application/vnd.openxmlformats-officedocument.wordprocessingml.document\r\n\r\n').encode() + data + f'\r\n--{boundary}--\r\n'.encode()
        request = urllib.request.Request(self.base + "sendDocument", data=body,
                                         headers={"Content-Type": "multipart/form-data; boundary=" + boundary})
        with urllib.request.urlopen(request, timeout=60) as response:
            result = json.load(response)
        if not result.get("ok"):
            raise RuntimeError("Hujjat yuborilmadi")
        return result["result"]

    def api(self, method, **payload):
        request = urllib.request.Request(
            self.base + method,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(request, timeout=40) as response:
            result = json.load(response)
        if not result.get("ok"):
            raise RuntimeError("Telegram so‘rovni qabul qilmadi")
        return result["result"]

    def menu(self,actor):
        keyboard=main_menu(self.accounts.is_admin(actor) if actor is not None else False,self.accounts.is_owner(actor))
        keyboard['inline_keyboard'].insert(3,[{'text':'🔐 Maxsus bo‘lim','callback_data':'sp:home'}])
        return keyboard

    def show_home(self, chat_id, actor=None):
        self.api("sendMessage", chat_id=chat_id,
                 text="🏠 Asosiy menyu\n\nHujjat toping, firmangiz rekvizitlarini saqlang yoki profilingizni sozlang.",
                 reply_markup=self.menu(actor))

    def handle(self, update):
        # Navigation replaces the clicked bot menu, never a user's command.
        callback=update.get('callback_query',{})
        data=callback.get('data','')
        message=callback.get('message',{})
        navigation=data in {'home','documents','companies','profile','history','wallet','search','contract_check','admin','owner','sp:home'} or data.startswith(('section:','cat:','bulk:','legalpage:','contract:','sp:kind:','sp:template:','re:','auto:','svc:','oth:','agr:','deal:','poa:','apl:','api:','kid:','pet:','pa:','nt:','ord:','act:','pag:','po:','ni:','nr:'))
        if not navigation or update.get('_command') or not message.get('message_id'):
            return self._handle(update)
        original=self.api
        prior=self.__dict__.get('api')
        had_override='api' in self.__dict__
        replaced=False
        def menu_api(method,**payload):
            nonlocal replaced
            if method=='sendMessage' and not replaced and payload.get('chat_id')==message.get('chat',{}).get('id') and payload.get('reply_markup',{}).get('inline_keyboard'):
                replaced=True
                payload['message_id']=message['message_id']
                method='editMessageText'
            if method=='editMessageText' and payload.get('message_id')==message['message_id']:
                replaced=True
                if payload.get('text')==message.get('text') and payload.get('reply_markup')==message.get('reply_markup'):
                    return message
            return original(method,**payload)
        self.api=menu_api
        try:return self._handle(update)
        finally:
            if had_override:self.api=prior
            else:del self.api

    def _handle(self, update):
        actor=identity(update)
        if self.privacy.handle(update):return
        if actor is not None:self.billing.ensure(actor)
        incoming=update.get('message',{})
        value=incoming.get('text','').strip()
        if value.startswith('/'):
            token=value.split()[0]
            parts=token.split('@',1)
            if len(parts)==2 and parts[1].lower()!=getattr(self,'command_username','ihujjatbot').lower():return
            command=parts[0][1:]
            known={name for name,label in BOT_COMMANDS}|{'menu','owner','admin'}
            if command not in known or command=='help':
                text=('❓ Noma’lum buyruq. /start — asosiy menyu, /help — yordam.' if command not in known else 'ℹ️ Buyruqlar\n\n'+'\n'.join('/'+name+' — '+label for name,label in BOT_COMMANDS))
                self.api('sendMessage',chat_id=incoming['chat']['id'],text=text)
                return
            target={'documents':'documents','companies':'companies','profile':'profile','history':'history','balance':'wallet','search':'search','check':'contract_check'}.get(command)
            if target and actor is not None:
                self.handle({'callback_query':{'id':'local-command','from':incoming['from'],'message':incoming,'data':target},'_command':True})
                return
        callback = update.get("callback_query")
        if self.special.handle(update):
            if callback and not update.get('_command'):self.api('answerCallbackQuery',callback_query_id=callback['id'])
            return
        if self.broadcast.handle(update):
            if callback and not update.get('_command'):self.api('answerCallbackQuery',callback_query_id=callback['id'])
            return
        if callback:
            if not update.get('_command'):self.api("answerCallbackQuery", callback_query_id=callback["id"])
            data=callback.get('data','')
            if data=='fill:back':
                if actor is not None:self.api('deleteMessage',chat_id=actor,message_id=callback['message']['message_id'])
                return
            if data.startswith('fill:bot:'):
                if actor is None:return
                ident=data.split(':')[-1]
                callback['data']='lease:start' if ident=='2703' else 'doc:start:'+ident
            elif data=='lease:start' or data.startswith('doc:start:'):
                row=self.companies.db.execute("SELECT value FROM access_settings WHERE key='miniapp_url'").fetchone()
                if actor is not None and row and row[0].startswith('https://'):
                    ident='2703' if data=='lease:start' else data.split(':')[-1]
                    try:spec=self.mini.spec(ident,actor)
                    except (ValueError,PermissionError) as error:self.api('sendMessage',chat_id=actor,text=str(error));return
                    from urllib.parse import urlencode
                    url=row[0].split('?')[0]+'?'+urlencode({'template':spec.id})
                    self.api('sendMessage',chat_id=actor,text=display_title(spec.id,spec.title)+'\n\nHujjatni qanday to‘ldirasiz?',reply_markup={'inline_keyboard':[[{'text':'📱 Mini App orqali','web_app':{'url':url}}],[{'text':'💬 Bot orqali','callback_data':'fill:bot:'+spec.id}],[{'text':'⬅️ Orqaga','callback_data':'fill:back'}]]})
                    return
            if callback.get('data')=='contract_check':
                if actor is not None:
                    self.api('sendMessage',chat_id=actor,text='🔍 Shartnomani tekshirish\n\n⏳ Tez kunda',reply_markup={'inline_keyboard':[[{'text':'🏠 Asosiy menyu','callback_data':'home'}]]})
                return
            if self.wallet.handle(update):
                return
            if self.archive.handle(update):
                return
            if self.upload.handle(update):
                return
            if self.account.handle(update):
                return
            if self.profile.handle(update):
                return
            if callback.get('data') == 'search':
                self.profile.sessions.pop(callback.get('message', {}).get('chat', {}).get('id'), None)
            if self.search.handle(update):
                return
            if self.lease.handle(update):
                return
            if self.legal.handle(update):
                return
            message = callback.get("message")
            if not message:
                return
            data = callback.get("data", "")
            if data == "home":
                text = "🏠 Asosiy menyu\n\nKerakli bo‘limni tanlang:"
                keyboard = self.menu(identity(update))
            elif data=='documents':
                text,keyboard=documents_menu()
            elif data.startswith('cat:'):
                parts=data.split(':')
                if len(parts)!=4 or parts[1] not in NODES:return
                try:
                    if parts[2]=='page':text,keyboard=self.catalog_view(parts[1],int(parts[3]))
                    elif parts[2]=='doc':text,keyboard=self.catalog_card(parts[1],parts[3])
                    else:return
                except ValueError:return
            elif data.startswith('bulk:'):
                parts=data.split(':')
                if len(parts)!=4 or parts[2] not in bulk.SECTIONS:
                    return
                try:
                    if parts[1]=='page':text,keyboard=bulk.list_view(parts[2],int(parts[3]))
                    elif parts[1]=='doc':text,keyboard=bulk.contract_view(parts[2],parts[3])
                    else:return
                except ValueError:
                    return
            elif data.startswith("legalpage:") or data.startswith("contract:"):
                prefix, value = data.split(":", 1)
                try:
                    text, keyboard = (list_view if prefix == "legalpage" else contract_view)(int(value))
                except ValueError:
                    return
            elif data.startswith(("re:", "auto:", "svc:", "oth:", "agr:", "deal:", "poa:", "apl:", "api:", "kid:", "pet:", "pa:", "nt:", "ord:", "act:", "pag:", "po:", "ni:", "nr:")):
                parts = data.split(":")
                module = {"re": estate, "auto": auto, "svc": services, "oth": other, "agr": agreements, "deal": deals, "poa": powers, "apl": applications_legal, "api": applications_individual, "kid": applications_kids, "pet": petitions, "pa": personnel_applications, "nt": notifications, "ord": commands, "act": acts, "pag": personnel_agreements, "po": personnel_other, "ni": notarial_inheritance, "nr": notarial_registration}[parts[0]]
                if len(parts) != 3:
                    return
                try:
                    if parts[1] == "page":
                        text, keyboard = module.list_view(int(parts[2]))
                    elif parts[1] == "contract":
                        text, keyboard = module.contract_view(parts[2])
                    else:
                        return
                except ValueError:
                    return
            elif data.startswith("section:") and data[8:] in NODES:
                node=data[8:]
                if any(d['node']==node for d in self.customs.list()):text,keyboard=self.catalog_view(node)
                else:text, keyboard = section_view(node)
            else:
                return
            if message.get("text") == text and message.get('reply_markup') == keyboard:
                return
            if update.get('_command'):self.api('sendMessage',chat_id=message['chat']['id'],text=text,reply_markup=keyboard)
            else:self.api("editMessageText", chat_id=message["chat"]["id"],message_id=message["message_id"], text=text, reply_markup=keyboard)
            return
        message = update.get("message", {})
        if self.wallet.handle(update):
            return
        if self.archive.handle(update):
            return
        if self.upload.handle(update):
            return
        if self.account.handle(update):
            return
        if self.profile.handle(update):
            return
        if self.search.handle(update):
            return
        if self.lease.handle(update):
            return
        if self.legal.handle(update):
            return
        if "text" not in message:
            return
        chat_id = message["chat"]["id"]
        if message["text"].strip() and message["text"].split()[0].split("@")[0] in ("/start", "/menu"):
            self.show_home(chat_id,identity(update))
        else:
            self.api("sendMessage", chat_id=chat_id,
                     text="Kerakli bo‘limni menyudan tanlang. Menyu uchun /start bosing.",
                     reply_markup=self.menu(identity(update)))

    def run(self):
        self.command_username=self.api('getMe')['username']
        commands=[{'command':name,'description':label} for name,label in BOT_COMMANDS]
        self.api('setMyCommands',commands=commands,scope={'type':'all_private_chats'})
        self.api('setChatMenuButton',menu_button={'type':'commands'})
        # Existing webhook is preserved; setup must use a polling-compatible bot.
        if self.api("getWebhookInfo").get("url"):
            raise RuntimeError("Botda webhook mavjud. Polling uchun alohida bot ishlating.")
        print("Bot ishga tushdi. To‘xtatish: Ctrl+C", flush=True)
        offset = None
        while True:
            try:
                updates = self.api("getUpdates", offset=offset, timeout=1 if self.broadcast.pending() or self.mini.pending() else 5,
                                   allowed_updates=["message", "callback_query"])
                for update in updates:
                    try:
                        self.handle(update)
                    except Exception as error:
                        if hasattr(self,'report_error'):self.report_error('update',error)
                        print("Xabarni qayta ishlashda xato. /start orqali qayta urinib ko‘ring.", flush=True)
                    offset = update["update_id"] + 1
                self.broadcast.process()
                self.mini.process()
                if hasattr(self,'privacy_maintenance'):self.privacy_maintenance()
            except urllib.error.HTTPError as error:
                if hasattr(self,'report_error'):self.report_error('telegram-api',error)
                print("Telegram HTTP xatosi:", error.code, flush=True)
                if error.code in (401, 409):
                    raise SystemExit("Tokenni va botning boshqa jarayonda ishlamayotganini tekshiring.") from None
                time.sleep(3)
            except (urllib.error.URLError, TimeoutError) as error:
                if hasattr(self,'report_error'):self.report_error('network',error)
                print("Ulanish uzildi. Qayta urinilmoqda...", flush=True)
                time.sleep(3)
            except Exception as error:
                # Dropped connections, Telegram ok:false and a busy database must not end polling.
                if hasattr(self,'report_error'):self.report_error('poll-loop',error)
                print("Ichki xato. Qayta urinilmoqda...", flush=True)
                time.sleep(3)


if __name__ == "__main__":
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        raise SystemExit("TELEGRAM_BOT_TOKEN muhit o‘zgaruvchisini kiriting.")
    try:
        Bot(token).run()
    except KeyboardInterrupt:
        print("Bot to‘xtatildi.")
    except Exception:
        raise SystemExit("Botni ishga tushirib bo‘lmadi. Token va internet ulanishini tekshiring.") from None
