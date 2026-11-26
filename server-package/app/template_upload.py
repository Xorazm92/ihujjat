"""Admin-only DOCX upload wizard with an explicit publication step."""
import secrets
import time
from pathlib import Path
from accounts import identity
from custom_templates import analyze,MAX_FILE

class TemplateUpload:
    def __init__(self,bot):self.bot,self.sessions=bot,{}
    def send(self,chat,text,rows=None):
        self.bot.api('sendMessage',chat_id=chat,text=text,reply_markup={'inline_keyboard':rows or [[{'text':'⬅️ Admin paneli','callback_data':'admin'}]]})
    def action(self,s,action,value='0'):return f"upl:{s['nonce']}:{action}:{value}"
    def categories(self,actor,s,node=None):
        from bot import NODES,SECTIONS,grid
        children=NODES[node]['children'] if node else list(SECTIONS)
        s.update(mode='category',nonce=secrets.token_hex(4))
        buttons=[{'text':NODES[key]['title'][:35],'callback_data':self.action(s,'node',key)} for key in children]
        rows=grid(buttons)
        if node:rows.append([{'text':'⬅️ Yuqori bo‘lim','callback_data':self.action(s,'node',NODES[node]['parent'] or 'root')}])
        rows.append([{'text':'Bekor qilish','callback_data':'admin'}])
        self.send(actor,'📂 Yangi shablon joylashadigan ichki bo‘limni tanlang.\n\n'+(NODES[node]['title'] if node else 'Hujjatlar'),rows)
    def handle(self,update):
        for actor in list(self.sessions):
            if self.sessions[actor]['expires']<time.time():del self.sessions[actor]
        cb=update.get('callback_query');msg=cb.get('message',{}) if cb else update.get('message',{})
        chat=msg.get('chat',{}).get('id');actor=identity(update);data=cb.get('data','') if cb else '';value=msg.get('text','').strip() if not cb else ''
        command=value.split()[0].split('@')[0] if value else ''
        if data in {'home','documents','admin','owner','profile','companies','search'} or data.startswith(('section:','doc:start:','lease:start','cat:')) or command in {'/start','/menu','/cancel'}:
            s=self.sessions.pop(chat,None)
            if command=='/cancel' and s:self.send(chat,'Yangi shablon qo‘shish bekor qilindi. Shablon e’lon qilinmadi.');return True
            return False
        relevant=data in {'admin:template_add','admin:template_example'} or data.startswith('upl:') or chat in self.sessions
        if not relevant:return False
        if actor is None or not self.bot.accounts.is_admin(actor):
            self.sessions.pop(chat,None);self.send(chat,'Bu amal faqat admin va owner uchun, shaxsiy chatda ishlaydi.');return True
        if data=='admin:template_example':
            path=Path(__file__).parent/'Admin_shablon_namunasi.docx'
            self.bot.send_document(actor,path.read_bytes(),path.name)
            self.send(actor,'Worddagi {{Maydon nomi}} belgilarini o‘z hujjatingizga qo‘ying. Bir xil belgi takrorlansa javob bir marta so‘raladi. {{Telefon?}} kabi ? belgisi maydonni ixtiyoriy qiladi.');return True
        if data=='admin:template_add':
            personal=self.bot.account.sessions.get(actor,{})
            if self.bot.account.busy(actor) or personal.get('mode') in {'question','review'}:
                self.send(actor,'Avval joriy tahrirni yakunlang yoki /cancel bosing.');return True
            self.bot.search.sessions.pop(actor,None);self.bot.profile.sessions.pop(actor,None);self.bot.account.sessions.pop(actor,None)
            self.sessions[actor]={'mode':'title','nonce':secrets.token_hex(4),'expires':time.time()+3600}
            self.send(actor,'➕ Yangi shablon\n\nHujjat nomini yozing (1–150 belgi).\nKeyin bo‘limni tanlaysiz va Word faylini yuborasiz.\nBekor qilish: /cancel');return True
        s=self.sessions.get(actor)
        if cb and data.startswith('upl:'):
            parts=data.split(':')
            if not s or len(parts)!=4 or parts[1]!=s['nonce']:self.send(actor,'Shablon tugmasi eskirgan. Qo‘shishni qayta boshlang.');return True
            action,target=parts[2:]
            from bot import NODES
            if action=='node' and s['mode']=='category':
                if target=='root':self.categories(actor,s)
                elif target in NODES:
                    if NODES[target]['children']:self.categories(actor,s,target)
                    else:
                        s.update(node=target,mode='file',nonce=secrets.token_hex(4))
                        self.send(actor,'📄 Endi .docx faylini hujjat sifatida yuboring (5 MB gacha).\n\nO‘zgaradigan joylar: {{Sotuvchi korxonaning nomi}}, {{Xaridorning STIR raqami}}.\nIxtiyoriy maydon: {{Telefon?}}.\n\nOddiy matn va format saqlanadi.',[[{'text':'📄 Tayyor namuna','callback_data':'admin:template_example'}],[{'text':'Bekor qilish','callback_data':'admin'}]])
            elif action=='publish' and s['mode']=='review':
                try:
                    ident=self.bot.customs.publish(actor,self.bot.accounts,s['node'],s['title'],s['docx'],NODES)
                except (ValueError,PermissionError) as error:self.send(actor,str(error));return True
                self.sessions.pop(actor,None);self.bot.refresh_custom_search()
                self.send(actor,'✅ Shablon qo‘shildi. Hujjatlar ro‘yxati va qidiruvda darhol chiqadi.',[[{'text':'📝 Shablonni sinash','callback_data':'doc:start:'+ident},{'text':'📂 Bo‘lim','callback_data':'section:'+s['node']}],[{'text':'⬅️ Admin paneli','callback_data':'admin'}]])
            elif action=='preview' and s['mode']=='review':
                self.bot.send_document(actor,s['docx'],'Shablon_tekshirish.docx')
            return True
        if s and not cb:
            if value.startswith('/'):
                self.send(actor,'Kerakli ma’lumotni yuboring yoki /cancel bosing.');return True
            if s['mode']=='title':
                if not value or len(value)>150 or any(ord(c)<32 for c in value):self.send(actor,'Hujjat nomini bitta qatorda 1–150 belgi bilan yozing.');return True
                s['title']=value;self.categories(actor,s)
            elif s['mode']=='file':
                document=msg.get('document',{})
                if not document.get('file_name','').lower().endswith('.docx') or document.get('file_size',0)>MAX_FILE:
                    self.send(actor,'5 MB dan kichik .docx fayl yuboring.');return True
                try:
                    docx=self.bot.download_docx(document);fields,body=analyze(docx)
                except ValueError as error:self.send(actor,str(error));return True
                except Exception:self.send(actor,'Faylni yuklab bo‘lmadi. Qayta yuboring.');return True
                s.update(mode='review',docx=docx,fields=fields,nonce=secrets.token_hex(4))
                from bot import NODES
                path=[];current=s['node']
                while current is not None:path.append(NODES[current]['title']);current=NODES[current]['parent']
                text='Shablonni tekshiring:\n\n'+s['title']+'\nBo‘lim: '+' → '.join(reversed(path))+'\nMaydonlar: '+str(len(fields))+'\n\n'
                for i,f in enumerate(fields):
                    line=f"{i+1}. {f['label']}"+(' (ixtiyoriy)' if f['optional'] else '')+'\n'
                    if len(text)+len(line)>3500:self.send(actor,text);text=''
                    text+=line
                self.send(actor,text+'\nTasdiqlasangiz barcha foydalanuvchilar uchun qo‘shiladi.',[[{'text':'📄 Wordni ko‘rish','callback_data':self.action(s,'preview')}],[{'text':'✅ Shablonni qo‘shish','callback_data':self.action(s,'publish')}],[{'text':'Bekor qilish','callback_data':'admin'}]])
            elif s['mode']=='category':self.send(actor,'Bo‘limni yuqoridagi tugmalar orqali tanlang.')
            else:self.send(actor,'Wordni tekshirib, qo‘shish yoki bekor qilish tugmasini bosing.')
            return True
        return False
