"""Versioned privacy notice, explicit consent and data-rights requests."""
import hashlib,json,os,secrets,time
from datetime import datetime,timezone
from pathlib import Path
from accounts import identity

def now():return datetime.now(timezone.utc).isoformat()

class Privacy:
    def __init__(self,bot,config=None):
        self.bot,self.db=bot,bot.companies.db
        self.config=config if config is not None else self.load_config()
        self.sessions={}
        self.db.executescript('''CREATE TABLE IF NOT EXISTS privacy_consents(user_id INTEGER PRIMARY KEY,version TEXT NOT NULL,digest TEXT NOT NULL,accepted_at TEXT NOT NULL,withdrawn_at TEXT);
        CREATE TABLE IF NOT EXISTS privacy_requests(id TEXT PRIMARY KEY,owner INTEGER NOT NULL,kind TEXT NOT NULL,created_at TEXT NOT NULL,state TEXT NOT NULL DEFAULT 'pending');
        CREATE TABLE IF NOT EXISTS privacy_documents(digest TEXT PRIMARY KEY,version TEXT NOT NULL,privacy_text TEXT NOT NULL,terms_text TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS privacy_events(seq INTEGER PRIMARY KEY,owner INTEGER NOT NULL,action TEXT NOT NULL,digest TEXT NOT NULL,created_at TEXT NOT NULL);''')
        self.version='2026-10-16.2'
        self.digest=hashlib.sha256((self.document('privacy')+'\n'+self.document('terms')).encode()).hexdigest()
        if self.enabled():
            if not self.config.get('operator_name') or not self.config.get('contact') or self.config.get('retention_days')!=90:raise ValueError('Privacy configuration incomplete')
            with self.db:self.db.execute('INSERT OR IGNORE INTO privacy_documents VALUES (?,?,?,?)',(self.digest,self.version,self.document('privacy'),self.document('terms')))
    def load_config(self):
        path=Path(os.environ.get('BOT_RUNTIME_DIR',Path(__file__).parent/'runtime'))/'privacy-config.json'
        return json.loads(path.read_text(encoding='utf8')) if path.exists() else {'enabled':False}
    def enabled(self):return self.config.get('enabled',False)
    def valid(self,user):
        if not self.enabled():return True
        row=self.db.execute('SELECT version,digest,withdrawn_at FROM privacy_consents WHERE user_id=?',(user,)).fetchone()
        return bool(row and row[0]==self.version and row[1]==self.digest and row[2] is None)
    def require(self,user):
        if not self.valid(user):raise PermissionError('Davom etishdan oldin botda /start orqali shartlar bilan tanishib, rozilik bering.')
    def document(self,kind):
        owner=self.config.get('operator_name','[Xizmat egasi belgilanmagan]');contact=self.config.get('contact','[Aloqa belgilanmagan]')
        days=self.config.get('retention_days',90)
        if kind=='terms':
            return f'''iHujjat — Foydalanish shartlari
Versiya: 2026-10-16.2
Xizmat egasi: {owner}
Murojaat: {contact}

1. Xizmat shablon asosida hujjat tayyorlash vositasidir. U advokat xulosasi yoki individual yuridik maslahat o‘rnini bosmaydi. Hujjatni ishlatishdan oldin uning mazmuni, taraflari va shartlarini tekshiring.
2. Faqat to‘g‘ri ma’lumot kiriting. Boshqa shaxs ma’lumotini kiritishda tegishli rozilik, vakolat yoki boshqa qonuniy asos bo‘lishi kerak. Botdan noqonuniy maqsadda foydalanmang.
3. Birinchi 5 ta muvaffaqiyatli yuborilgan hujjat bepul. Keyingi hujjat 1 000 Ucoin. 1 Ucoin = 1 so‘m. Hisobni owner yoki vakolatli admin to‘ldiradi. Ucoin bot xizmatlari uchun ichki hisob birligidir.
4. Ucoin Word muvaffaqiyatli yuborilganda yechiladi. Yuborish tasdiqlanmasa avtomatik qayta yechilmaydi. Saqlangan hujjatni qayta yuklash bepul. Tasdiqlangan maxsus bo‘lim hujjatlari bepul.
5. Noto‘g‘ri yechim, texnik xato, balans yoki qaytarish bo‘yicha {contact} orqali murojaat qiling. Murojaat individual ko‘rib chiqiladi; qonun bilan berilgan huquqlar cheklanmaydi.
6. Lokal hujjatlar {days} kun saqlanadi. Telegramdagi nusxalar alohida boshqariladi; tafsilotlar Maxfiylik siyosatida. Faylingizni o‘zingizga yuklab oling.
7. Shartlar yoki ishlov berish maqsadi o‘zgarsa yangi versiya ko‘rsatiladi va qayta tasdiq so‘raladi.'''
        return f'''iHujjat — Maxfiylik siyosati
Versiya: 2026-10-16.2
Operator: {owner}
Murojaat: {contact}

1. Maqsad: hujjat tayyorlash va yetkazish, saqlangan firmalarni qayta ishlatish, hujjatlar tarixini ko‘rsatish, balans va xizmat xavfsizligini yuritish.
2. Ma’lumotlar: Telegram ID; ixtiyoriy ism, telefon va profil matni; firma rekvizitlari; tanlangan hujjatga zarur javoblar (jumladan F.I.Sh., manzil, pasport yoki JSHSHIR kiritilsa); Word fayllari; xizmat va balans yozuvlari; rozilik versiyasi va vaqti. Pasport yoki JSHSHIR ro‘yxatdan o‘tish uchun so‘ralmaydi.
3. Qayerda: operator boshqaruvidagi saqlash tizimi va zaxira nusxalarida. Mini App so‘rovlari hozir Cloudflare tunnelidan o‘tadi. Botdagi yozishmalar va Word fayllar Telegram orqali uzatiladi, hujjat nusxasi operatorning yopiq Telegram arxiv kanaliga ham yuboriladi. Telegram va Cloudflare infratuzilmasining faqat O‘zbekistonda joylashishi kafolatlanmaydi.
4. Kim ko‘rishi mumkin: foydalanuvchi o‘z ma’lumotlarini; operator va vazifasi uchun vakolat berilgan shaxslar zarur doirada; arxiv kanaliga kirish huquqi bor shaxslar undagi hujjatlarni. Huquqiy asos mavjud bo‘lsa vakolatli organlarga berilishi mumkin. AI xizmatiga hujjat tahlili hozir ishlamaydi.
5. Muddat: lokal yaratilgan hujjat va javoblar yaratilganidan {days} kun o‘tgach tozalanadi. Tugagan Mini App ishlaridagi javoblar tozalanadi, eski draftlar muddati tugagach o‘chiriladi. Firmalar va profil xizmatdan foydalanish davomida yoki o‘chirish murojaatigacha saqlanadi. Balans va rozilik dalillari huquqiy zarurat alohida baholangan holda saqlanadi.
6. Lokal zaxiralar ko‘pi bilan 7 kun saqlanadi; ma’lumot o‘chirilgandan keyin oldingi zaxirada shu muddatgacha qolishi mumkin. Telegramdagi eski kanal nusxalari avtomatik 90 kunlik tozalashga kirmaydi: operator ularni qo‘lda boshqaradi. Sizga yuborilgan, yuklab olingan yoki boshqa shaxsga ulashilgan nusxalarni to‘liq o‘chirish kafolatlanmaydi.
7. Huquqlar: /mydata — botdagi ma’lumotlaringiz haqida ma’lumot; /delete_data — o‘chirish uchun murojaat; /withdraw — rozilikni qaytarish va yangi ishlovni to‘xtatish. Murojaatlar {contact} orqali ham qabul qilinadi. Ayrim nusxalarni o‘chirish va qonuniy saqlash asoslari operator tomonidan tekshiriladi; tugallanmagan ish avtomatik tugallangan deb belgilanmaydi.
8. Hisobga kirishni himoyalang, ortiqcha ma’lumot kiritmang. Boshqa shaxs ma’lumotlari uchun tegishli huquqiy asosga ega bo‘ling. Zarur yuridik tekshiruvsiz rozilik xorijga uzatish yoki maxsus ma’lumotlarga ishlov berishning barcha talablarini bajardi deb hisoblanmaydi.'''
    def send(self,user,text,rows=None):
        payload={'chat_id':user,'text':text}
        if rows:payload['reply_markup']={'inline_keyboard':rows}
        return self.bot.api('sendMessage',**payload)
    def prompt(self,user):
        nonce=secrets.token_hex(6);self.sessions[user]={'nonce':nonce,'expires':time.time()+1800}
        self.send(user,'iHujjat’ga xush kelibsiz!\n\nDavom etishdan oldin Maxfiylik siyosati va Foydalanish shartlarini o‘qing.\n\nMa’lumotlar lokal bazada, zaxiralarda va Telegram’da saqlanadi. Mini App Cloudflare orqali ishlaydi. Lokal hujjatlar 90 kun saqlanadi; Telegram kanalidagi eski nusxalar qo‘lda boshqariladi.\n\nTasdiqlash — shu maqsadlarda zarur ma’lumotlaringizga ishlov berishga rozilik va xizmat shartlarini qabul qilishdir.',[[{'text':'🔒 Maxfiylik siyosati','callback_data':'privacy:notice'}],[{'text':'📃 Foydalanish shartlari','callback_data':'privacy:terms'}],[{'text':'✅ O‘qidim va roziman','callback_data':'privacy:accept:'+nonce}],[{'text':'Hozircha rozilik bermayman','callback_data':'privacy:decline'}]])
    def clear_sessions(self,user):
        for flow in [self.bot.lease,self.bot.profile,self.bot.account,self.bot.wallet,self.bot.search,self.bot.special,self.bot.archive,self.bot.upload,self.bot.broadcast]:
            if hasattr(flow,'sessions'):flow.sessions.pop(user,None)
        self.bot.legal.active.pop(user,None)
    def request(self,user,kind):
        row=self.db.execute("SELECT id FROM privacy_requests WHERE owner=? AND kind=? AND state='pending'",(user,kind)).fetchone()
        if row:return row[0]
        ident=secrets.token_hex(6)
        with self.db:self.db.execute('INSERT INTO privacy_requests(id,owner,kind,created_at) VALUES (?,?,?,?)',(ident,user,kind,now()))
        return ident
    def withdraw(self,user,kind='withdraw'):
        with self.db:
            self.db.execute('UPDATE privacy_consents SET withdrawn_at=? WHERE user_id=?',(now(),user))
            self.db.execute('INSERT INTO privacy_events(owner,action,digest,created_at) VALUES (?,?,?,?)',(user,'withdraw',self.digest,now()))
            self.db.execute("UPDATE mini_requests SET state='failed',payload='{}',result='Rozilik qaytarib olingan.' WHERE owner=? AND state IN ('draft','queued')",(user,))
        self.clear_sessions(user)
        return self.request(user,kind)
    def handle(self,update):
        user=identity(update)
        if user is None or not self.enabled():return False
        cb=update.get('callback_query');msg=update.get('message',{});data=cb.get('data','') if cb else ''
        command=msg.get('text','').split()[0].split('@')[0] if msg.get('text','').strip() else ''
        if cb and data.startswith('privacy:'):self.bot.api('answerCallbackQuery',callback_query_id=cb['id'])
        if data in {'privacy:notice','privacy:terms'} or command in {'/privacy','/terms'}:
            kind='terms' if data=='privacy:terms' or command=='/terms' else 'privacy'
            self.send(user,self.document(kind),[[{'text':'⬅️ Rozilik oynasi','callback_data':'privacy:home'}]]);return True
        if data=='privacy:home':self.prompt(user);return True
        if data=='privacy:requests':
            if not self.bot.accounts.is_owner(user):self.send(user,'Faqat owner uchun.');return True
            rows=self.db.execute("SELECT id,owner,kind,created_at FROM privacy_requests WHERE state='pending' ORDER BY created_at LIMIT 15").fetchall()
            text='Maxfiylik murojaatlari\n\n'+('\n\n'.join(f'ID: {r[0]}\nFoydalanuvchi: {r[1]}\nTuri: {r[2]}\nVaqt: {r[3]}' for r in rows) if rows else 'Yangi murojaat yo‘q.')
            self.send(user,text+'\n\nTelegram, zaxira va maxsus eski baza nusxalarini ham tekshiring. Murojaatni bajarish avtomatik tasdiqlanmaydi.',[[{'text':'⬅️ Owner paneli','callback_data':'owner'}]]);return True
        if data.startswith('privacy:accept:'):
            session=self.sessions.get(user,{})
            if session.get('nonce')!=data.split(':')[-1] or session.get('expires',0)<time.time():self.prompt(user);return True
            with self.db:
                self.db.execute('INSERT OR REPLACE INTO privacy_consents VALUES (?,?,?,?,NULL)',(user,self.version,self.digest,now()))
                self.db.execute('INSERT INTO privacy_events(owner,action,digest,created_at) VALUES (?,?,?,?)',(user,'accept',self.digest,now()))
            self.sessions.pop(user,None);self.bot.billing.ensure(user);self.bot.show_home(user,user);return True
        if data=='privacy:decline':
            self.sessions.pop(user,None);self.send(user,'Rozilik berilmadi. Yangi ma’lumot kiritish uchun /start orqali qaytishingiz mumkin. Murojaat: '+self.config['contact']);return True
        if command=='/mydata' or data=='privacy:mydata':
            counts={name:self.db.execute('SELECT COUNT(*) FROM '+name+' WHERE '+field+'=?',(user,)).fetchone()[0] for name,field in [('companies','owner'),('generated_documents','owner'),('personal_profiles','user_id')]}
            consent=self.db.execute('SELECT accepted_at,withdrawn_at FROM privacy_consents WHERE user_id=?',(user,)).fetchone()
            self.send(user,f"Sizning ma’lumotlaringiz\n\nTelegram ID: {user}\nFirmalar: {counts['companies']}\nLokal hujjatlar: {counts['generated_documents']}\nProfil yozuvi: {counts['personal_profiles']}\nRozilik: {consent[0] if consent else 'Berilmagan'}\nQaytarilgan: {consent[1] if consent and consent[1] else 'Yo‘q'}\n\nTo‘liq ma’lumot, tuzatish yoki nusxa so‘rash: {self.config['contact']}",[[{'text':'O‘chirishni so‘rash','callback_data':'privacy:delete'}],[{'text':'Rozilikni qaytarish','callback_data':'privacy:withdraw'}],[{'text':'🔒 Maxfiylik siyosati','callback_data':'privacy:notice'}]]);return True
        if command in {'/delete_data','/withdraw'} or data in {'privacy:delete','privacy:withdraw'}:
            action='withdraw' if command=='/withdraw' or data=='privacy:withdraw' else 'delete'
            nonce=secrets.token_hex(6);self.sessions[user]={'nonce':nonce,'expires':time.time()+600,'action':action}
            self.send(user,'Tasdiqlasangiz yangi ishlov to‘xtatiladi va operatorga murojaat qayd etiladi. Bu barcha Telegram nusxalari darhol o‘chirildi degani emas. Balans avtomatik yo‘qotilmaydi.',[[{'text':'Tasdiqlayman','callback_data':'privacy:confirm:'+nonce}],[{'text':'Bekor qilish','callback_data':'privacy:cancel'}]]);return True
        if data.startswith('privacy:confirm:'):
            s=self.sessions.get(user,{})
            if s.get('nonce')!=data.split(':')[-1] or s.get('expires',0)<time.time() or s.get('action') not in {'delete','withdraw'}:self.send(user,'Tasdiq eskirgan. /mydata orqali qaytadan boshlang.');return True
            ident=self.withdraw(user,s['action']);self.sessions.pop(user,None)
            self.send(user,'Murojaat qayd etildi: '+ident+'\nYangi ma’lumotlarga ishlov berish to‘xtatildi. Operator: '+self.config['contact']);return True
        if data=='privacy:cancel':self.sessions.pop(user,None);self.send(user,'Bekor qilindi.');return True
        if data.startswith('privacy:'):return True
        if not self.valid(user):self.prompt(user);return True
        return False
