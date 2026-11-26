"""Private contract access, delegated approvals and private engine adapter."""
import importlib.util
import json
import secrets
import time
import sys
from pathlib import Path
from accounts import identity

class Special:
    def __init__(self,bot):
        self.bot,self.db,self.sessions=bot,bot.companies.db,{}
        self.db.executescript('''CREATE TABLE IF NOT EXISTS special_access(user_id INTEGER PRIMARY KEY,state TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS special_operators(user_id INTEGER PRIMARY KEY);
        CREATE TABLE IF NOT EXISTS special_audit(seq INTEGER PRIMARY KEY,actor INTEGER,target INTEGER,action TEXT,created REAL);''')
    def allowed(self,user):
        return self.bot.accounts.is_owner(user) or bool(self.db.execute("SELECT 1 FROM special_access WHERE user_id=? AND state='approved'",(user,)).fetchone())
    def operator(self,user):
        return self.bot.accounts.is_owner(user) or (self.bot.accounts.is_admin(user) and bool(self.db.execute('SELECT 1 FROM special_operators WHERE user_id=?',(user,)).fetchone()))
    def grant_operator(self,actor,target,enabled):
        if not self.bot.accounts.is_owner(actor):raise PermissionError('Faqat owner uchun.')
        if target not in self.bot.accounts.admins():raise ValueError('Avval admin sifatida qo‘shing.')
        with self.db:
            if enabled:self.db.execute('INSERT OR IGNORE INTO special_operators VALUES (?)',(target,))
            else:self.db.execute('DELETE FROM special_operators WHERE user_id=?',(target,))
            self.db.execute('INSERT INTO special_audit(actor,target,action,created) VALUES (?,?,?,?)',(actor,target,'operator:'+str(enabled),time.time()))
    def decide(self,actor,target,state):
        if not self.operator(actor):raise PermissionError('Ruxsat yo‘q.')
        if state not in {'approved','rejected','revoked'}:raise ValueError('Holat noto‘g‘ri.')
        with self.db:
            self.db.execute('INSERT OR REPLACE INTO special_access VALUES (?,?)',(target,state))
            self.db.execute('INSERT INTO special_audit(actor,target,action,created) VALUES (?,?,?,?)',(actor,target,state,time.time()))
    def engine(self):
        if hasattr(self,'_engine'):return self._engine
        folder=Path(__file__).resolve().parent
        import os
        runtime=Path(os.environ.get('BOT_RUNTIME_DIR',folder/'runtime'))
        config=json.loads((runtime/'special-config.json').read_text(encoding='utf8'))
        root=Path(config['engine_root'])
        name='private_contract_engine'
        if name not in sys.modules:
            spec=importlib.util.spec_from_file_location(name,root/'contract_bot/__init__.py',submodule_search_locations=[str(root/'contract_bot')])
            module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module)
        from importlib import import_module
        modules={key:import_module(name+'.'+key) for key in ['fields','companies','documents','store']}
        modules['documents'].ROOT=root
        self._engine=dict(modules,root=root,db_path=Path(config['db_path']),output=runtime/'special-generated')
        return self._engine
    def spec(self,ident,owner):
        if not self.allowed(owner):raise PermissionError('Maxsus bo‘limga kirish ruxsati kerak.')
        return SpecialSpec(self,ident)
    def send(self,user,text,rows=None):
        self.bot.api('sendMessage',chat_id=user,text=text,reply_markup={'inline_keyboard':rows or [[{'text':'🏠 Asosiy menyu','callback_data':'home'}]]})
    def session(self,user,kind):
        s={'kind':kind,'nonce':secrets.token_hex(4),'expires':time.time()+3600};self.sessions[user]=s;return s
    def handle(self,update):
        cb=update.get('callback_query');data=cb.get('data','') if cb else ''
        if not data.startswith('sp:'):return False
        user=identity(update)
        if user is None:return True
        if data=='sp:home':
            if not self.allowed(user):
                state=self.db.execute('SELECT state FROM special_access WHERE user_id=?',(user,)).fetchone()
                self.send(user,'🔐 Maxsus bo‘lim\n\n'+('So‘rovingiz tasdiqlanishi kutilmoqda.' if state and state[0]=='pending' else 'Kirish uchun ruxsat so‘rang.'),[[{'text':'📨 Kirish uchun so‘rov','callback_data':'sp:request'}],[{'text':'🏠 Asosiy menyu','callback_data':'home'}]]);return True
            count=self.db.execute("SELECT COUNT(*) FROM generated_documents WHERE owner=? AND template_id LIKE 'sp_%'",(user,)).fetchone()[0]
            self.send(user,f'🔐 Maxsus bo‘lim\n\nShartnoma turini tanlang. Ushbu bo‘lim ruxsat berilgan foydalanuvchilar uchun bepul.\nYaratilgan hujjatlar: {count}',[[{'text':'📋 Doimiy shartnomalar','callback_data':'sp:kind:r'}],[{'text':'📄 Bir martalik shartnomalar','callback_data':'sp:kind:o'}],[{'text':'🏠 Asosiy menyu','callback_data':'home'}]]);return True
        if data=='sp:request':
            if self.allowed(user):self.send(user,'Sizda kirish ruxsati bor.');return True
            row=self.db.execute('SELECT state FROM special_access WHERE user_id=?',(user,)).fetchone()
            if not row or row[0]!='pending':
                with self.db:self.db.execute("INSERT OR REPLACE INTO special_access VALUES (?,'pending')",(user,))
            self.send(user,'So‘rov saqlandi. Owner yoki ruxsat berilgan admin “Maxsus kirishlar” orqali tasdiqlaydi.');return True
        if data.startswith('sp:kind:'):
            if not self.allowed(user):self.send(user,'Maxsus bo‘limga ruxsat kerak.');return True
            kind=data.split(':')[-1]
            if kind not in {'r','o'}:return True
            label='Buxgalteriya xizmatlari shartnomasi' if kind=='r' else 'Buxgalteriya hisobini qayta tiklash shartnomasi'
            self.send(user,'Shartnoma shablonini tanlang:',[[{'text':label,'callback_data':'sp:template:'+kind}],[{'text':'⬅️ Maxsus bo‘lim','callback_data':'sp:home'}]]);return True
        if data.startswith('sp:template:'):
            if not self.allowed(user):self.send(user,'Maxsus bo‘limga ruxsat kerak.');return True
            kind=data.split(':')[-1]
            if kind not in {'r','o'}:return True
            label='Buxgalteriya xizmatlari shartnomasi' if kind=='r' else 'Buxgalteriya hisobini qayta tiklash shartnomasi'
            self.send(user,label+'\n\nIjrochi firma to‘ldirish jarayonining ichida tanlanadi. Buyurtmachi rekvizitlari alohida kiritiladi.',[[{'text':'📝 Hujjatni to‘ldirish','callback_data':'doc:start:sp_'+kind}],[{'text':'⬅️ Shablonlarga qaytish','callback_data':'sp:kind:'+kind}]]);return True
        if data in {'sp:operators','sp:access'}:
            if not (self.bot.accounts.is_owner(user) if data=='sp:operators' else self.operator(user)):
                self.send(user,'Ruxsat yo‘q.');return True
            kind='operator' if data=='sp:operators' else 'access';s=self.session(user,kind)
            if kind=='operator':
                rows=[[{'text':('✅ ' if self.operator(target) else '➕ ')+str(target),'callback_data':f"sp:{s['nonce']}:operator:{target}"}] for target in self.bot.accounts.admins()]
                text='Maxsus bo‘lim kirishini tasdiqlovchi adminlar'
            else:
                entries=self.db.execute('SELECT user_id,state FROM special_access ORDER BY CASE state WHEN \'pending\' THEN 0 ELSE 1 END,user_id').fetchall()
                rows=[[{'text':str(target)+' · '+state,'callback_data':f"sp:{s['nonce']}:access:{target}"}] for target,state in entries[:40]]
                text='Maxsus kirishlar · Kutilayotgan so‘rovlar birinchi\nTasdiqlash yoki ruxsatni bekor qilish uchun tanlang.'
            self.send(user,text,rows+[[{'text':'⬅️ Panel','callback_data':'owner' if self.bot.accounts.is_owner(user) else 'admin'}]]);return True
        parts=data.split(':');s=self.sessions.get(user)
        if not s or s['expires']<time.time() or len(parts)<3 or parts[1]!=s['nonce']:
            self.send(user,'Tugma eskirgan. Panelni qayta oching.');return True
        action=parts[2]
        if not self.operator(user):self.send(user,'Ruxsat olib tashlangan.');return True
        if len(parts)==4 and parts[3].isdigit() and action in {'operator','access'}:
            target=int(parts[3])
            if action=='operator' and not self.bot.accounts.is_owner(user):return True
            s.update(target=target,enabled=not (self.operator(target) if action=='operator' else self.allowed(target)),nonce=secrets.token_hex(4))
            self.send(user,f"{target}: {'ruxsat berish' if s['enabled'] else 'ruxsatni olib tashlash'}?",[[{'text':'✅ Tasdiqlash','callback_data':f"sp:{s['nonce']}:confirm"}],[{'text':'Bekor qilish','callback_data':'sp:operators' if action=='operator' else 'sp:access'}]])
        elif action=='confirm' and 'target' in s:
            try:
                if s['kind']=='operator':self.grant_operator(user,s['target'],s['enabled'])
                else:self.decide(user,s['target'],'approved' if s['enabled'] else 'revoked')
                self.sessions.pop(user,None);self.send(user,'Ruxsat yangilandi.')
            except (PermissionError,ValueError) as error:self.send(user,str(error))
        return True

class SpecialSpec:
    special=True
    def __init__(self,service,ident):
        import re
        match=re.fullmatch(r'sp_([ro])(?:_([0-9]+))?',ident)
        if not match:raise ValueError('Maxsus hujjat topilmadi.')
        self.service,self.id=service,ident;self.kind='regular' if match[1]=='r' else 'once';self.issuer=match[2]
        engine=service.engine()
        if self.issuer is not None and (self.issuer not in engine['companies'].BY_ID or (self.kind=='once' and self.issuer!='2')):raise ValueError('Ijrochi noto‘g‘ri.')
        self.title='Doimiy xizmat shartnomasi' if self.kind=='regular' else 'Bir martalik xizmat shartnomasi'
        self.source='';self.ready=True;self.data={'output_prefix':'Maxsus'};self.filename=self.id+'.docx'
        self.optional=set(engine['fields'].OPTIONAL)
        labels={'name':'Buyurtmachi tashkilot nomi','inn':'Buyurtmachi tashkilot STIR','address':'Buyurtmachi yuridik manzili','account':'Buyurtmachi hisob raqami','bank':'Buyurtmachi bank nomi','mfo':'Buyurtmachi MFO','director':'Buyurtmachi rahbar F.I.Sh.','phone':'Buyurtmachi telefon raqami'}
        self.fields=[{'id':key,'label':labels.get(key,engine['fields'].label(key,self.kind)),'prompt':labels.get(key,engine['fields'].label(key,self.kind))} for key in engine['fields'].field_order(self.kind)]
    def issuer_options(self):
        return [dict(id=c.id,name=c.full_name,inn=c.inn,address=c.address,bank=c.bank,account=c.account,mfo=c.mfo,director=c.director,phone=c.phone) for c in self.service.engine()['companies'].COMPANIES if self.kind=='regular' or c.id=='2']
    def for_issuer(self,issuer):
        if str(issuer) not in {c['id'] for c in self.issuer_options()}:raise ValueError('Ijrochi firmani tanlang.')
        return SpecialSpec(self.service,'sp_'+('r' if self.kind=='regular' else 'o')+'_'+str(issuer))
    def validate(self,key,value):
        if key in self.optional and value.strip() in {'','-'}:return ''
        if any(ord(c)<32 for c in value):raise ValueError('Bitta qatorda yozing.')
        return self.service.engine()['fields'].validate(key,value)
    def validate_complete(self,answers):self.service.engine()['fields'].validate_complete(self.kind,answers)
    def make_docx(self,answers):raise ValueError('Shaxs va tasdiqlash kaliti kerak.')
    def make_for(self,owner,key,answers):
        if not self.service.allowed(owner):raise PermissionError('Maxsus bo‘lim ruxsati olib tashlangan.')
        if self.issuer is None:raise ValueError('Ijrochi firmani tanlang.')
        self.validate_complete(answers);engine=self.service.engine();store=engine['store'].Store(engine['db_path'])
        # Share the original SQLite number allocator. Both bots serialize on its
        # BEGIN IMMEDIATE transaction, so counters cannot diverge.
        ident='unified_'+key.replace(':','_')
        session={'id':ident,'kind':self.kind,'company':self.issuer,'data':answers}
        row=store.confirm(owner,session,engine['documents'].generate,engine['output'])
        return Path(row['path']).read_bytes()
