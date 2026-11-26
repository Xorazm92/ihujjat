"""Optional personal profiles and owner-controlled administrator permissions."""
import json
import re
import secrets
import time

PERSONAL=[('name','Ism / F.I.Sh.'),('phone','Telefon raqami'),('about','O‘zingiz haqingizda')]

class AccountStore:
    def __init__(self,connection):
        self.db=connection
        self.db.execute('CREATE TABLE IF NOT EXISTS personal_profiles (user_id INTEGER PRIMARY KEY, data TEXT NOT NULL)')
        self.db.execute('CREATE TABLE IF NOT EXISTS administrators (user_id INTEGER PRIMARY KEY)')
        self.db.execute('CREATE TABLE IF NOT EXISTS access_settings (key TEXT PRIMARY KEY, value TEXT NOT NULL)')
        self.db.commit()
    def owner_id(self):
        row=self.db.execute("SELECT value FROM access_settings WHERE key='owner_id'").fetchone()
        return int(row[0]) if row else None
    def set_owner(self,user_id):
        # Called only by the trusted local setup; no Telegram owner self-assignment.
        if not isinstance(user_id,int) or not 0<user_id<2**63:raise ValueError('ID noto‘g‘ri')
        with self.db:self.db.execute("INSERT OR REPLACE INTO access_settings VALUES ('owner_id',?)",(str(user_id),))
    def is_owner(self,user_id):return user_id is not None and user_id==self.owner_id()
    def is_admin(self,user_id):
        return self.is_owner(user_id) or bool(self.db.execute('SELECT 1 FROM administrators WHERE user_id=?',(user_id,)).fetchone())
    def admins(self):return [row[0] for row in self.db.execute('SELECT user_id FROM administrators ORDER BY user_id')]
    def add_admin(self,actor,target):
        if not self.is_owner(actor):raise PermissionError('Faqat owner uchun')
        if not isinstance(target,int) or not 0<target<2**63:raise ValueError('Telegram ID noto‘g‘ri')
        if target==self.owner_id():raise ValueError('Owner allaqachon barcha huquqlarga ega.')
        with self.db:self.db.execute('INSERT OR IGNORE INTO administrators VALUES (?)',(target,))
    def remove_admin(self,actor,target):
        if not self.is_owner(actor):raise PermissionError('Faqat owner uchun')
        with self.db:
            self.db.execute('DELETE FROM administrators WHERE user_id=?',(target,))
            if self.db.execute("SELECT 1 FROM sqlite_master WHERE name='special_operators'").fetchone():self.db.execute('DELETE FROM special_operators WHERE user_id=?',(target,))
            if self.db.execute("SELECT 1 FROM sqlite_master WHERE name='broadcast_operators'").fetchone():self.db.execute('DELETE FROM broadcast_operators WHERE user_id=?',(target,))
            if self.db.execute("SELECT 1 FROM sqlite_master WHERE name='wallet_operators'").fetchone():self.db.execute('DELETE FROM wallet_operators WHERE user_id=?',(target,))
    def profile(self,user_id):
        row=self.db.execute('SELECT data FROM personal_profiles WHERE user_id=?',(user_id,)).fetchone()
        return json.loads(row[0]) if row else {key:'' for key,_ in PERSONAL}
    def save_profile(self,user_id,data):
        clean={key:validate_personal(key,data.get(key,'') or '-') for key,_ in PERSONAL}
        with self.db:self.db.execute('INSERT OR REPLACE INTO personal_profiles VALUES (?,?)',(user_id,json.dumps(clean,ensure_ascii=False)))

def validate_personal(key,value):
    value=value.strip()
    if value=='-':return ''
    limit={'name':150,'phone':40,'about':500}[key]
    if not value or len(value)>limit or any(ord(c)<32 for c in value):raise ValueError(f'1–{limit} belgidan iborat matnni bitta qatorda yozing yoki bo‘sh qoldiring.')
    if key=='phone':
        digits=re.sub(r'\D','',value)
        if not re.fullmatch(r'\+?[0-9 ()-]+',value) or not 7<=len(digits)<=15:raise ValueError('Telefonni raqamlar bilan kiriting. Masalan: +998901234567.')
    return value

def identity(update):
    callback=update.get('callback_query');message=callback.get('message',{}) if callback else update.get('message',{})
    sender=callback.get('from',{}) if callback else message.get('from',{})
    chat=message.get('chat',{})
    actor=sender.get('id')
    return actor if chat.get('type')=='private' and actor==chat.get('id') else None

class AccountFlow:
    def __init__(self,bot,store):self.bot,self.store,self.sessions=bot,store,{}
    def send(self,chat,text,rows=None):
        self.bot.api('sendMessage',chat_id=chat,text=text,reply_markup={'inline_keyboard':rows or [[{'text':'🏠 Asosiy menyu','callback_data':'home'}]]})
    def busy(self,actor):
        profile=self.bot.profile.sessions.get(actor,{})
        return actor in self.bot.lease.sessions or actor in self.bot.legal.active or profile.get('mode') in {'question','review','edit_number','delete'}
    def action(self,session,action):return 'acct:'+session['nonce']+':'+action
    def personal_home(self,actor):
        self.sessions.pop(actor,None);data=self.store.profile(actor)
        role='Owner' if self.store.is_owner(actor) else 'Admin' if self.store.is_admin(actor) else 'Foydalanuvchi'
        text=f'👤 Profil\n\nTelegram ID: {actor}\nHuquq: {role}\n\n'+'\n'.join(label+': '+(data.get(key) or 'Kiritilmagan') for key,label in PERSONAL)+'\n\nBu ma’lumotlarni to‘ldirish ixtiyoriy.'
        self.send(actor,text,[[{'text':'✏️ Ism','callback_data':'personal:name'},{'text':'📱 Telefon','callback_data':'personal:phone'}],[{'text':'📝 O‘zim haqimda','callback_data':'personal:about'}],[{'text':'🔒 Ma’lumotlarim va maxfiylik','callback_data':'privacy:mydata'}],[{'text':'🏠 Asosiy menyu','callback_data':'home'}]])
    def admin_home(self,actor):
        self.sessions.pop(actor,None)
        rows=[[{'text':'➕ Yangi shablon','callback_data':'admin:template_add'},{'text':'📄 Shablon namunasi','callback_data':'admin:template_example'}],[{'text':'📊 Statistika','callback_data':'admin:stats'},{'text':'📂 Hujjatlar holati','callback_data':'admin:documents'}]]
        if self.bot.billing.is_operator(actor):rows.append([{'text':'💰 Hisob to‘ldirish','callback_data':'wallet:credit'}])
        if self.bot.broadcast.allowed(actor):rows.append([{'text':'📢 Ommaviy xabar','callback_data':'bc:new'},{'text':'📊 Yuborish holati','callback_data':'bc:status'}])
        if self.bot.special.operator(actor):rows.append([{'text':'🔐 Maxsus kirishlar','callback_data':'sp:access'}])
        self.send(actor,'🛠 Admin paneli\n\nHujjatlar va shablonlarni boshqarish.',rows+[[{'text':'🏠 Asosiy menyu','callback_data':'home'}]])
    def owner_home(self,actor):
        self.sessions.pop(actor,None)
        self.send(actor,f'👑 Owner paneli\n\nOwner ID: {self.store.owner_id()}\nAdminlar: {len(self.store.admins())}',[[{'text':'👥 Adminlar','callback_data':'owner:admins:0'},{'text':'➕ Admin qo‘shish','callback_data':'owner:add'}],[{'text':'🗄 Arxiv kanali','callback_data':'archive:home'},{'text':'🛠 Admin paneli','callback_data':'admin'}],[{'text':'💰 Hisob to‘ldirish','callback_data':'wallet:credit'},{'text':'🔐 Balans adminlari','callback_data':'wallet:operators'}],[{'text':'📢 Xabar ruxsatlari','callback_data':'bc:permissions'}],[{'text':'🔒 Maxfiylik murojaatlari','callback_data':'privacy:requests'}],[{'text':'🔐 Maxsus kirishlar','callback_data':'sp:access'},{'text':'🛡 Maxsus adminlar','callback_data':'sp:operators'}],[{'text':'🏠 Asosiy menyu','callback_data':'home'}]])
    def admins_view(self,actor,page):
        ids=self.store.admins();count=max(1,(len(ids)+4)//5)
        if not 0<=page<count:return
        s={'kind':'admins','nonce':secrets.token_hex(4),'expires':time.time()+3600};self.sessions[actor]=s
        rows=[[{'text':'🗑 '+str(ident),'callback_data':self.action(s,'remove'+str(ident))}] for ident in ids[page*5:page*5+5]]
        nav=[]
        if page:nav.append({'text':'◀️ Oldingi','callback_data':f'owner:admins:{page-1}'})
        if page+1<count:nav.append({'text':'Keyingi ▶️','callback_data':f'owner:admins:{page+1}'})
        if nav:rows.append(nav)
        rows.extend([[{'text':'➕ Admin qo‘shish','callback_data':'owner:add'}],[{'text':'⬅️ Owner paneli','callback_data':'owner'}]])
        self.send(actor,'👥 Adminlar\n\n'+('\n'.join(str(i) for i in ids[page*5:page*5+5]) if ids else 'Hozircha admin qo‘shilmagan.')+'\n\nO‘chirish uchun tegishli ID tugmasini bosing.',rows)
    def handle(self,update):
        for owner in list(self.sessions):
            if self.sessions[owner]['expires']<time.time():del self.sessions[owner]
        cb=update.get('callback_query');msg=cb.get('message',{}) if cb else update.get('message',{})
        chat_id=msg.get('chat',{}).get('id');data=cb.get('data','') if cb else '';value=msg.get('text','').strip() if not cb else ''
        actor=identity(update);command=value.split()[0].split('@')[0] if value else ''
        if command=='/id':
            if actor is None:self.send(chat_id,'Telegram ID uchun botning shaxsiy chatiga o‘ting.')
            else:
                role='Owner' if self.store.is_owner(actor) else 'Admin' if self.store.is_admin(actor) else 'Foydalanuvchi'
                self.send(actor,f'Telegram ID: {actor}\nHuquq: {role}')
            return True
        if command in {'/owner','/admin'}:data=command[1:]
        if data in {'home','documents','companies','search'} or data.startswith(('section:','doc:start:','lease:start')) or command in {'/start','/menu','/cancel'}:
            s=self.sessions.pop(chat_id,None)
            if command=='/cancel' and s:self.send(chat_id,'Tahrir bekor qilindi.');return True
            return False
        relevant=data in {'profile','admin','owner'} or data.startswith(('personal:','admin:','owner:','acct:')) or chat_id in self.sessions
        if not relevant:return False
        if actor is None:self.send(chat_id,'Bu bo‘lim botning shaxsiy chatida ishlaydi.');return True
        if data=='owner' or data.startswith('owner:'):
            if not self.store.is_owner(actor):self.send(actor,'Owner paneliga kirish huquqingiz yo‘q.');return True
        if data=='admin' or data.startswith('admin:'):
            if not self.store.is_admin(actor):self.send(actor,'Admin paneliga kirish huquqingiz yo‘q.');return True
        if data=='profile' or data=='admin' or data=='owner' or data.startswith(('personal:','admin:','owner:')):
            if self.busy(actor):self.send(actor,'Avval joriy to‘ldirishni yakunlang yoki /cancel bosing.');return True
            self.bot.profile.sessions.pop(actor,None);self.bot.search.sessions.pop(actor,None)
        if data=='profile':self.personal_home(actor);return True
        if data=='admin':self.admin_home(actor);return True
        if data=='owner':self.owner_home(actor);return True
        if data.startswith('personal:'):
            key=data.split(':')[-1]
            if key not in dict(PERSONAL):return True
            s={'kind':'personal','key':key,'mode':'question','nonce':secrets.token_hex(4),'expires':time.time()+3600};self.sessions[actor]=s
            self.send(actor,dict(PERSONAL)[key]+'\n\nMa’lumotni yozing yoki bo‘sh qoldiring.',[[{'text':'Bo‘sh qoldirish','callback_data':self.action(s,'skip')}],[{'text':'⬅️ Profil','callback_data':'profile'}]])
            return True
        if data.startswith('admin:'):
            action=data.split(':')[-1]
            if action=='stats':
                companies=self.store.db.execute('SELECT COUNT(*) FROM companies').fetchone()[0]
                profiles=self.store.db.execute('SELECT COUNT(*) FROM personal_profiles').fetchone()[0]
                self.send(actor,f'📊 Statistika\n\nSaqlangan firmalar: {companies}\nSaqlangan profillar: {profiles}\nAdminlar: {len(self.store.admins())}',[[{'text':'⬅️ Admin paneli','callback_data':'admin'}]])
            elif action=='documents':
                docs=self.bot.search.index.documents.values();unavailable=sum(bool(d.get('unavailable')) for d in docs)
                total=len(self.bot.search.index.documents);custom=sum(bool(d.get('custom')) for d in self.bot.search.index.documents.values())
                self.send(actor,f'📂 Hujjatlar holati\n\nJami: {total}\nYuklangan: {total-unavailable}\nAdmin qo‘shgan shablonlar: {custom}\nManbasi ochilmayapti: {unavailable}',[[{'text':'⬅️ Admin paneli','callback_data':'admin'},{'text':'📂 Hujjatlar','callback_data':'documents'}]])
            return True
        if data=='owner:add':
            self.sessions[actor]={'kind':'admin_add','mode':'question','nonce':secrets.token_hex(4),'expires':time.time()+3600}
            self.send(actor,'Admin qilmoqchi bo‘lgan foydalanuvchining raqamli Telegram ID’sini yozing.\nBekor qilish: /cancel',[[{'text':'⬅️ Owner paneli','callback_data':'owner'}]]);return True
        if data.startswith('owner:admins:'):
            part=data.split(':')[-1]
            if part.isdigit():self.admins_view(actor,int(part))
            return True
        s=self.sessions.get(actor)
        if cb and data.startswith('acct:'):
            parts=data.split(':')
            if not s or len(parts)!=3 or parts[1]!=s['nonce']:self.send(actor,'Tugma eskirgan. Bo‘limni qayta oching.');return True
            action=parts[2]
            if s['kind'] in {'admin_add','admins','admin_remove'} and not self.store.is_owner(actor):self.sessions.pop(actor,None);self.send(actor,'Owner huquqi talab qilinadi.');return True
            if s['kind']=='personal':
                if action=='skip' and s['mode']=='question':self.personal_review(actor,s,'')
                elif action=='save' and s['mode']=='review':
                    data=self.store.profile(actor);data[s['key']]=s['value'];self.store.save_profile(actor,data);self.personal_home(actor)
            elif action=='confirm' and s['kind']=='admin_add' and s['mode']=='review':
                try:self.store.add_admin(actor,s['target']);self.owner_home(actor)
                except ValueError as error:self.send(actor,str(error))
            elif action.startswith('remove') and s['kind']=='admins' and action[6:].isdigit():
                target=int(action[6:])
                if target not in self.store.admins():self.send(actor,'Admin topilmadi.');return True
                s.update(kind='admin_remove',target=target,nonce=secrets.token_hex(4))
                self.send(actor,f'{target} uchun admin huquqini olib tashlaysizmi?',[[{'text':'Ha, olib tashlash','callback_data':self.action(s,'confirm')}],[{'text':'Bekor qilish','callback_data':'owner'}]])
            elif action=='confirm' and s['kind']=='admin_remove':self.store.remove_admin(actor,s['target']);self.owner_home(actor)
            return True
        if s and not cb:
            if s['kind'] in {'admin_add','admins','admin_remove'} and not self.store.is_owner(actor):self.sessions.pop(actor,None);self.send(actor,'Owner huquqi talab qilinadi.');return True
            if value.startswith('/'):self.send(actor,'Ma’lumot yozing yoki /cancel bosing.');return True
            if s['kind']=='personal' and s['mode']=='question':
                contact=msg.get('contact',{})
                if s['key']=='phone' and contact.get('user_id')==actor:value=contact.get('phone_number','')
                try:self.personal_review(actor,s,validate_personal(s['key'],value))
                except ValueError as error:self.send(actor,str(error))
            elif s['kind']=='admin_add' and s['mode']=='question':
                if not value.isascii() or not value.isdigit() or not 0<int(value)<2**63:self.send(actor,'Musbat raqamli Telegram ID kiriting.');return True
                s.update(target=int(value),mode='review',nonce=secrets.token_hex(4))
                self.send(actor,f'{s["target"]} ni admin qilishni tasdiqlaysizmi?',[[{'text':'✅ Tasdiqlash','callback_data':self.action(s,'confirm')}],[{'text':'Bekor qilish','callback_data':'owner'}]])
            elif s['kind'] in {'personal','admin_add'}:self.send(actor,'Tasdiqlash yoki orqaga qaytish tugmasini bosing.')
            else:return False
            return True
        return False
    def personal_review(self,actor,s,value):
        s.update(value=value,mode='review',nonce=secrets.token_hex(4))
        self.send(actor,dict(PERSONAL)[s['key']]+': '+(value or 'Bo‘sh')+'\n\nSaqlaysizmi?',[[{'text':'✅ Saqlash','callback_data':self.action(s,'save')}],[{'text':'⬅️ Profil','callback_data':'profile'}]])
