"""Ucoin ledger: five free deliveries, then 1000 Ucoin per new Word."""
import secrets
import time
from datetime import datetime,timezone,timedelta
from accounts import identity

PRICE=1000
FREE=5
TZ=timezone(timedelta(hours=5))

class InsufficientFunds(ValueError):pass

class BillingStore:
    def __init__(self,connection,access):
        self.db,self.access=connection,access
        self.db.execute('CREATE TABLE IF NOT EXISTS wallets (user_id INTEGER PRIMARY KEY,balance INTEGER NOT NULL DEFAULT 0 CHECK(balance>=0),free_used INTEGER NOT NULL DEFAULT 0 CHECK(free_used>=0 AND free_used<=5))')
        self.db.execute('CREATE TABLE IF NOT EXISTS wallet_operators (user_id INTEGER PRIMARY KEY)')
        self.db.execute('''CREATE TABLE IF NOT EXISTS billing_reservations (owner INTEGER NOT NULL,request_key TEXT NOT NULL,kind TEXT NOT NULL,state TEXT NOT NULL,document_seq INTEGER UNIQUE,PRIMARY KEY(owner,request_key))''')
        self.db.execute('''CREATE TABLE IF NOT EXISTS wallet_ledger (seq INTEGER PRIMARY KEY AUTOINCREMENT,entry_key TEXT UNIQUE NOT NULL,owner INTEGER NOT NULL,actor INTEGER NOT NULL,kind TEXT NOT NULL,amount INTEGER NOT NULL,note TEXT NOT NULL,document_seq INTEGER,created_at TEXT NOT NULL)''')
        self.db.commit()
    def ensure(self,user):
        with self.db:self.db.execute('INSERT OR IGNORE INTO wallets(user_id) VALUES (?)',(user,))
    def has_wallet(self,user):return bool(self.db.execute('SELECT 1 FROM wallets WHERE user_id=?',(user,)).fetchone())
    def is_operator(self,user):
        return self.access.is_owner(user) or (self.access.is_admin(user) and bool(self.db.execute('SELECT 1 FROM wallet_operators WHERE user_id=?',(user,)).fetchone()))
    def grant(self,actor,target,enabled):
        if not self.access.is_owner(actor):raise PermissionError('Faqat owner uchun.')
        if self.access.is_owner(target) or not self.access.is_admin(target):raise ValueError('Avval foydalanuvchini oddiy admin sifatida qo‘shing. Ownerda huquq allaqachon bor.')
        with self.db:
            if enabled:self.db.execute('INSERT OR IGNORE INTO wallet_operators VALUES (?)',(target,))
            else:self.db.execute('DELETE FROM wallet_operators WHERE user_id=?',(target,))
    def summary(self,user):
        self.ensure(user)
        balance,used=self.db.execute('SELECT balance,free_used FROM wallets WHERE user_id=?',(user,)).fetchone()
        holds=dict(self.db.execute("SELECT kind,COUNT(*) FROM billing_reservations WHERE owner=? AND state='held' GROUP BY kind",(user,)).fetchall())
        return {'balance':balance,'free_left':FREE-used,'available':balance-holds.get('paid',0)*PRICE,'held_paid':holds.get('paid',0)*PRICE,'held_free':holds.get('free',0)}
    def reservation(self,user,key):
        row=self.db.execute('SELECT kind,state,document_seq FROM billing_reservations WHERE owner=? AND request_key=?',(user,key)).fetchone()
        return dict(kind=row[0],state=row[1],document_seq=row[2]) if row else None
    def reserve(self,user,key):
        self.ensure(user)
        self.db.execute('BEGIN IMMEDIATE')
        try:
            prior=self.reservation(user,key)
            if prior and prior['state'] in {'held','settled'}:self.db.commit();return prior
            balance,used=self.db.execute('SELECT balance,free_used FROM wallets WHERE user_id=?',(user,)).fetchone()
            holds=dict(self.db.execute("SELECT kind,COUNT(*) FROM billing_reservations WHERE owner=? AND state='held' GROUP BY kind",(user,)).fetchall())
            if key.startswith('special:'):
                if not getattr(self,'special_allowed',lambda user:False)(user):raise PermissionError('Maxsus bo‘lim ruxsati kerak.')
                kind='special'
            elif FREE-used-holds.get('free',0)>0:kind='free'
            elif balance-holds.get('paid',0)*PRICE>=PRICE:kind='paid'
            else:raise InsufficientFunds('Bepul hujjatlar tugagan yoki boshqa hujjat uchun vaqtincha band. Yangi Word uchun 1 000 Ucoin kerak. Hisobingizni to‘ldiring.')
            if prior:self.db.execute("UPDATE billing_reservations SET kind=?,state='held' WHERE owner=? AND request_key=?",(kind,user,key))
            else:self.db.execute("INSERT INTO billing_reservations VALUES (?,?,?,'held',NULL)",(user,key,kind))
            self.db.commit();return self.reservation(user,key)
        except BaseException:self.db.rollback();raise
    def release(self,user,key):
        with self.db:self.db.execute("UPDATE billing_reservations SET state='released' WHERE owner=? AND request_key=? AND state='held'",(user,key))
    def recover_pending(self):
        # Called only by the runner after acquiring its exclusive process lock.
        with self.db:self.db.execute("UPDATE billing_reservations SET state='released' WHERE state='held'")
    def settle(self,user,key,document_seq):
        self.db.execute('BEGIN IMMEDIATE')
        try:
            r=self.reservation(user,key)
            if not r:raise ValueError('Hisob rezervi topilmadi.')
            if r['state']=='settled':
                if r['document_seq']!=document_seq:raise ValueError('To‘langan hujjat mos kelmadi.')
                self.db.execute("UPDATE generated_documents SET delivery_state='delivered' WHERE seq=?",(document_seq,));self.db.commit();return
            if r['state']!='held':raise ValueError('Hisob rezervi faol emas.')
            doc=self.db.execute('SELECT owner,request_key,document_id FROM generated_documents WHERE seq=?',(document_seq,)).fetchone()
            if not doc or doc[0]!=user or doc[1]!=key:raise ValueError('Hujjat egasi yoki rezerv mos kelmadi.')
            amount=0 if r['kind'] in {'free','special'} else -PRICE
            if r['kind']=='free':self.db.execute('UPDATE wallets SET free_used=free_used+1 WHERE user_id=?',(user,))
            elif r['kind']=='paid':self.db.execute('UPDATE wallets SET balance=balance-? WHERE user_id=?',(PRICE,user))
            self.db.execute('INSERT INTO wallet_ledger(entry_key,owner,actor,kind,amount,note,document_seq,created_at) VALUES (?,?,?,?,?,?,?,?)',('doc:'+str(document_seq),user,user,'special_word' if r['kind']=='special' else 'free_word' if amount==0 else 'paid_word',amount,doc[2],document_seq,datetime.now(TZ).isoformat()))
            self.db.execute("UPDATE billing_reservations SET state='settled',document_seq=? WHERE owner=? AND request_key=?",(document_seq,user,key))
            self.db.execute("UPDATE generated_documents SET delivery_state='delivered' WHERE seq=?",(document_seq,));self.db.commit()
        except BaseException:self.db.rollback();raise
    def credit(self,actor,user,amount,note,key):
        if not self.is_operator(actor):raise PermissionError('Hisob to‘ldirish huquqingiz yo‘q.')
        if not isinstance(user,int) or not 0<user<2**63 or not isinstance(amount,int) or isinstance(amount,bool) or not 0<amount<=10**9:raise ValueError('ID yoki summa noto‘g‘ri.')
        if not note.strip() or len(note)>200 or any(ord(c)<32 for c in note):raise ValueError('To‘lov izohi 1–200 belgi bo‘lsin.')
        self.ensure(user);self.db.execute('BEGIN IMMEDIATE')
        try:
            prior=self.db.execute('SELECT owner,actor,amount,note FROM wallet_ledger WHERE entry_key=?',('topup:'+key,)).fetchone()
            if prior:
                if prior!=(user,actor,amount,note):raise ValueError('Takroriy to‘lov kaliti mos kelmadi.')
                self.db.commit();return False
            balance=self.db.execute('SELECT balance FROM wallets WHERE user_id=?',(user,)).fetchone()[0]
            if balance+amount>10**12:raise ValueError('Balans chegarasi oshib ketadi.')
            self.db.execute('UPDATE wallets SET balance=balance+? WHERE user_id=?',(amount,user))
            self.db.execute('INSERT INTO wallet_ledger(entry_key,owner,actor,kind,amount,note,created_at) VALUES (?,?,?,?,?,?,?)',('topup:'+key,user,actor,'topup',amount,note,datetime.now(TZ).isoformat()));self.db.commit();return True
        except BaseException:self.db.rollback();raise
    def ledger(self,user):
        cursor=self.db.execute('SELECT kind,amount,note,created_at,actor FROM wallet_ledger WHERE owner=? ORDER BY seq DESC',(user,))
        return [dict(zip([c[0] for c in cursor.description],row)) for row in cursor]

class BillingFlow:
    def __init__(self,bot):self.bot,self.store,self.sessions=bot,bot.billing,{}
    def send(self,actor,text,rows=None):self.bot.api('sendMessage',chat_id=actor,text=text,reply_markup={'inline_keyboard':rows or [[{'text':'🏠 Asosiy menyu','callback_data':'home'}]]})
    def action(self,s,action):return 'pay:'+s['nonce']+':'+action
    def home(self,actor):
        self.sessions.pop(actor,None);summary=self.store.summary(actor)
        text=f"💳 Hisobim\n\nBalans: {summary['balance']:,} Ucoin\nBepul Word: {summary['free_left']}/{FREE}\nPullik Word: {PRICE:,} Ucoin\n1 Ucoin = 1 so‘m".replace(',',' ')
        if summary['held_paid'] or summary['held_free']:text+=f"\nVaqtincha band: {summary['held_paid']} Ucoin, {summary['held_free']} bepul Word. Bu hali hisobdan ayrilmagan."
        rows=[[{'text':'➕ Hisob to‘ldirish','callback_data':'wallet:help'},{'text':'📜 Operatsiyalar','callback_data':'wallet:ledger:0'}],[{'text':'🏠 Asosiy menyu','callback_data':'home'}]]
        if self.store.is_operator(actor):rows.insert(1,[{'text':'💰 Foydalanuvchi hisobini to‘ldirish','callback_data':'wallet:credit'}])
        self.send(actor,text+'\n\nHaq faqat yangi Word muvaffaqiyatli yuborilganda ayriladi. Oldingi to‘langan hujjatni qayta yuklash bepul.',rows)
    def handle(self,update):
        for owner in list(self.sessions):
            if self.sessions[owner]['expires']<time.time():del self.sessions[owner]
        cb=update.get('callback_query');msg=cb.get('message',{}) if cb else update.get('message',{})
        actor=identity(update);chat=msg.get('chat',{}).get('id');data=cb.get('data','') if cb else '';value=msg.get('text','').strip() if not cb else ''
        command=value.split()[0].split('@')[0] if value else ''
        if command=='/balance':data='wallet'
        if data in {'home','documents','owner','admin','profile','companies','search','history'} or data.startswith(('doc:start:','lease:start:','section:')) or command in {'/start','/menu','/cancel','/owner','/admin'}:
            s=self.sessions.pop(chat,None)
            if command=='/cancel' and s:self.send(chat,'Hisob to‘ldirish bekor qilindi.');return True
            return False
        relevant=data=='wallet' or data.startswith(('wallet:','pay:')) or chat in self.sessions
        if not relevant:return False
        if actor is None:self.send(chat,'Hisob uchun botning shaxsiy chatiga o‘ting.');return True
        if data=='wallet':self.home(actor);return True
        if data=='wallet:help':self.send(actor,f'1 000 so‘m = 1 000 Ucoin.\n\nHisob to‘ldirish uchun owner yoki balans to‘ldirish huquqi berilgan adminga murojaat qiling. To‘lov tasdiqlangach Ucoin qo‘shiladi.\n\nSizning Telegram ID: {actor}',[[{'text':'⬅️ Hisobim','callback_data':'wallet'}]]);return True
        if data.startswith('wallet:ledger:'):
            part=data.split(':')[-1]
            if not part.isdigit():return True
            page=int(part);items=self.store.ledger(actor);count=max(1,(len(items)+4)//5)
            if page>=count:return True
            text='📜 Operatsiyalar\n\n'
            for row in items[page*5:page*5+5]:
                kind={'special_word':'Maxsus hujjat — bepul','free_word':'Bepul Word','paid_word':'Pullik Word','topup':'Hisob to‘ldirish'}[row['kind']]
                text+=f"{kind}: {row['amount']:+} Ucoin\n{row['note']}\n{datetime.fromisoformat(row['created_at']).strftime('%d.%m.%Y %H:%M')}\n\n"
            if not items:text+='Hali operatsiya yo‘q.'
            nav=[]
            if page:nav.append({'text':'◀️','callback_data':f'wallet:ledger:{page-1}'})
            if page+1<count:nav.append({'text':'▶️','callback_data':f'wallet:ledger:{page+1}'})
            self.send(actor,text,([nav] if nav else [])+[[{'text':'⬅️ Hisobim','callback_data':'wallet'}]]);return True
        if data in {'wallet:credit','wallet:operators'}:
            if data.endswith('operators'):
                if not self.bot.accounts.is_owner(actor):self.send(actor,'Faqat owner uchun.');return True
                s={'kind':'grant','nonce':secrets.token_hex(4),'expires':time.time()+3600};self.sessions[actor]=s
                rows=[[{'text':('✅ ' if self.store.is_operator(user) else '➕ ')+str(user),'callback_data':self.action(s,'grant'+str(user))}] for user in self.bot.accounts.admins()]
                self.send(actor,'Balans to‘ldirish uchun maxsus ruxsat\n\nOddiy adminni tanlang. Ownerda huquq doim bor.',rows+[[{'text':'⬅️ Owner paneli','callback_data':'owner'}]]);return True
            if not self.store.is_operator(actor):self.send(actor,'Hisob to‘ldirish huquqingiz yo‘q.');return True
            if self.bot.account.busy(actor) or actor in self.bot.upload.sessions or self.bot.account.sessions.get(actor,{}).get('mode') in {'question','review'} or self.bot.archive.sessions.get(actor,{}).get('kind')=='bind':self.send(actor,'Avval joriy tahrirni tugating yoki /cancel bosing.');return True
            self.bot.profile.sessions.pop(actor,None);self.bot.account.sessions.pop(actor,None);self.bot.search.sessions.pop(actor,None);self.bot.archive.sessions.pop(actor,None)
            self.sessions[actor]={'kind':'credit','mode':'user','nonce':secrets.token_hex(4),'key':secrets.token_hex(16),'expires':time.time()+3600}
            self.send(actor,'Foydalanuvchining Telegram ID’sini yozing. U avval botda /start bosgan bo‘lishi kerak.\nBekor qilish: /cancel');return True
        s=self.sessions.get(actor)
        if cb and data.startswith('pay:'):
            parts=data.split(':')
            if not s or len(parts)!=3 or parts[1]!=s['nonce']:self.send(actor,'Tugma eskirgan. Amalni qayta boshlang.');return True
            action=parts[2]
            if s['kind']=='grant':
                if not self.bot.accounts.is_owner(actor):self.sessions.pop(actor,None);self.send(actor,'Faqat owner uchun.');return True
                if action.startswith('grant') and action[5:].isdigit():
                    user=int(action[5:]);enabled=not self.store.is_operator(user);s.update(target=user,enabled=enabled,nonce=secrets.token_hex(4))
                    self.send(actor,f"{user}: balans to‘ldirish huquqini {'berish' if enabled else 'olib tashlash'}?",[[{'text':'✅ Tasdiqlash','callback_data':self.action(s,'grantconfirm')}],[{'text':'Bekor qilish','callback_data':'owner'}]])
                elif action=='grantconfirm' and 'target' in s:
                    try:self.store.grant(actor,s['target'],s['enabled']);self.sessions.pop(actor,None);self.send(actor,'Ruxsat yangilandi.')
                    except ValueError as error:self.send(actor,str(error))
            elif action=='confirm' and s['kind']=='credit' and s['mode']=='review':
                try:self.store.credit(actor,s['target'],s['amount'],s['note'],s['key'])
                except (ValueError,PermissionError) as error:self.send(actor,str(error));return True
                self.sessions.pop(actor,None);self.send(actor,f"✅ {s['target']} hisobiga {s['amount']} Ucoin qo‘shildi.\nYangi balans: {self.store.summary(s['target'])['balance']} Ucoin.")
            return True
        if s and not cb:
            if s['kind']!='credit':return False
            if not self.store.is_operator(actor):self.sessions.pop(actor,None);self.send(actor,'Hisob to‘ldirish huquqi olib tashlangan.');return True
            if value.startswith('/'):self.send(actor,'Ma’lumot yozing yoki /cancel bosing.');return True
            if s['mode']=='user':
                if not value.isascii() or not value.isdigit() or not 0<int(value)<2**63 or not self.store.has_wallet(int(value)):self.send(actor,'ID noto‘g‘ri yoki foydalanuvchi botda hali /start bosmagan.');return True
                s.update(target=int(value),mode='amount');self.send(actor,'Qo‘shiladigan Ucoin miqdorini butun raqam bilan yozing.\n1 Ucoin = 1 so‘m.')
            elif s['mode']=='amount':
                if not value.isascii() or not value.isdigit() or not 0<int(value)<=10**9:self.send(actor,'1–1 000 000 000 oralig‘ida butun summa yozing.');return True
                s.update(amount=int(value),mode='note');self.send(actor,'To‘lov izohi yoki tasdiq raqamini yozing (1–200 belgi).')
            elif s['mode']=='note':
                if not value or len(value)>200 or any(ord(c)<32 for c in value):self.send(actor,'Izohni bitta qatorda 1–200 belgi bilan yozing.');return True
                s.update(note=value,mode='review',nonce=secrets.token_hex(4))
                self.send(actor,f"Telegram ID: {s['target']}\nQo‘shiladi: {s['amount']} Ucoin\nTo‘lov: {s['amount']} so‘m\nIzoh: {value}\n\nTo‘lovni tekshirgan bo‘lsangiz tasdiqlang.",[[{'text':'✅ Hisobga qo‘shish','callback_data':self.action(s,'confirm')}],[{'text':'Bekor qilish','callback_data':'admin'}]])
            else:self.send(actor,'Tasdiqlash yoki bekor qilish tugmasini bosing.')
            return True
        return False
