"""Owner-authorized, confirmed text broadcasts with durable per-user receipts."""
import secrets
import time
import urllib.error
import json
from accounts import identity

class BroadcastFlow:
    def __init__(self,bot):
        self.bot,self.db,self.sessions=bot,bot.companies.db,{}
        self.db.executescript('''CREATE TABLE IF NOT EXISTS broadcast_operators(user_id INTEGER PRIMARY KEY);
        CREATE TABLE IF NOT EXISTS broadcasts(id TEXT PRIMARY KEY,actor INTEGER NOT NULL,text TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS broadcast_recipients(job TEXT,user_id INTEGER,state TEXT NOT NULL,PRIMARY KEY(job,user_id));''')
    def allowed(self,user):
        return self.bot.accounts.is_owner(user) or (self.bot.accounts.is_admin(user) and bool(self.db.execute('SELECT 1 FROM broadcast_operators WHERE user_id=?',(user,)).fetchone()))
    def grant(self,actor,target,enabled):
        if not self.bot.accounts.is_owner(actor):raise PermissionError()
        if target not in self.bot.accounts.admins() or self.bot.accounts.is_owner(target):raise ValueError('Avval oddiy admin sifatida qo‘shing.')
        with self.db:
            if enabled:self.db.execute('INSERT OR IGNORE INTO broadcast_operators VALUES (?)',(target,))
            else:self.db.execute('DELETE FROM broadcast_operators WHERE user_id=?',(target,))
    def send(self,user,text,rows=None):
        self.bot.api('sendMessage',chat_id=user,text=text,reply_markup={'inline_keyboard':rows or [[{'text':'⬅️ Admin paneli','callback_data':'admin'}]]})
    def handle(self,update):
        actor=identity(update);cb=update.get('callback_query');message=cb.get('message',{}) if cb else update.get('message',{})
        data=cb.get('data','') if cb else '';value=message.get('text','').strip() if not cb else ''
        s=self.sessions.get(actor)
        if s and s['expires']<time.time():self.sessions.pop(actor,None);s=None
        if not data.startswith('bc:') and not s:return False
        if actor is None:return True
        if cb and not data.startswith('bc:'):
            self.sessions.pop(actor,None);return False
        if data in {'home','admin','owner'} or (not cb and value.split('@')[0] in {'/cancel','/start','/menu'}):
            self.sessions.pop(actor,None)
            if value=='/cancel':self.send(actor,'Ommaviy xabar bekor qilindi.');return True
            return False
        if data=='bc:permissions':
            if not self.bot.accounts.is_owner(actor):self.send(actor,'Faqat owner uchun.');return True
            s={'kind':'grant','nonce':secrets.token_hex(4),'expires':time.time()+3600};self.sessions[actor]=s
            rows=[[{'text':('✅ ' if self.allowed(user) else '➕ ')+str(user),'callback_data':f"bc:{s['nonce']}:select:{user}"}] for user in self.bot.accounts.admins()]
            self.send(actor,'📢 Xabar yuborish ruxsatlari\nAdminni tanlang. ✅ — ruxsat berilgan.',rows+[[{'text':'⬅️ Owner paneli','callback_data':'owner'}]]);return True
        if not self.allowed(actor):self.sessions.pop(actor,None);self.send(actor,'Ommaviy xabar yuborish huquqingiz yo‘q.');return True
        if data=='bc:status':self.status(actor);return True
        if data=='bc:new':
            if self.bot.account.busy(actor) or actor in self.bot.upload.sessions or actor in self.bot.wallet.sessions or self.bot.account.sessions.get(actor,{}).get('mode') in {'question','review'} or self.bot.archive.sessions.get(actor,{}).get('kind')=='bind':
                self.send(actor,'Avval joriy amalni tugating yoki /cancel bosing.');return True
            self.bot.search.sessions.pop(actor,None);self.bot.profile.sessions.pop(actor,None)
            self.sessions[actor]={'kind':'draft','nonce':secrets.token_hex(8),'expires':time.time()+3600}
            self.send(actor,'📢 Barchaga yuboriladigan matnni yozing (1–4000 belgi).\nAvval ko‘rib chiqib tasdiqlaysiz. Bekor qilish: /cancel');return True
        if data.startswith('bc:'):
            parts=data.split(':')
            if not s or len(parts)<3 or parts[1]!=s['nonce']:self.send(actor,'Tugma eskirgan. Qayta boshlang.');return True
            if s['kind']=='grant':
                if not self.bot.accounts.is_owner(actor):return True
                if len(parts)==4 and parts[2]=='select' and parts[3].isdigit():
                    target=int(parts[3]);s.update(target=target,enabled=not self.allowed(target),nonce=secrets.token_hex(4))
                    self.send(actor,f"{target} uchun xabar yuborish ruxsatini {'berish' if s['enabled'] else 'olib tashlash'}?",[[{'text':'✅ Tasdiqlash','callback_data':f"bc:{s['nonce']}:grant"}],[{'text':'Bekor qilish','callback_data':'owner'}]])
                elif parts[2]=='grant' and 'target' in s:
                    try:self.grant(actor,s['target'],s['enabled']);self.sessions.pop(actor,None);self.send(actor,'Ruxsat yangilandi.')
                    except ValueError as error:self.send(actor,str(error))
                return True
            if parts[2]=='send' and 'text' in s:
                # Fixed snapshot and nonce make repeated confirmations harmless.
                with self.db:
                    self.db.execute('INSERT OR IGNORE INTO broadcasts VALUES (?,?,?)',(s['nonce'],actor,s['text']))
                    self.db.executemany("INSERT OR IGNORE INTO broadcast_recipients VALUES (?,?,'pending')",[(s['nonce'],user) for user in s['users']])
                self.sessions.pop(actor,None);self.send(actor,'✅ Xabar yuborish navbatiga qo‘shildi. Natijani “Yuborish holati” orqali ko‘ring.')
            return True
        if s and s['kind']=='draft' and not cb:
            if not value or len(value)>4000 or value.startswith('/'):
                self.send(actor,'1–4000 belgili matn yuboring yoki /cancel bosing.');return True
            users=[r[0] for r in self.db.execute('SELECT user_id FROM wallets WHERE user_id>0')]
            s.update(text=value,users=users)
            self.send(actor,'📢 Xabar namunasi:\n\n'+value)
            self.send(actor,f"Qabul qiluvchilar: {len(users)} ta.\nBarchasiga yuborilsinmi?",[[{'text':'✅ Barchaga yuborish','callback_data':f"bc:{s['nonce']}:send"}],[{'text':'Bekor qilish','callback_data':'admin'}]])
            return True
        return False
    def pending(self):return bool(self.db.execute("SELECT 1 FROM broadcast_recipients WHERE state='pending' LIMIT 1").fetchone())
    def recover(self):
        with self.db:self.db.execute("UPDATE broadcast_recipients SET state='unknown' WHERE state='sending'")
    def process(self,limit=5):
        if time.time()<getattr(self,'retry_at',0):return
        rows=self.db.execute("SELECT r.job,r.user_id,b.actor,b.text FROM broadcast_recipients r JOIN broadcasts b ON b.id=r.job WHERE r.state='pending' LIMIT ?",(limit,)).fetchall()
        for job,user,actor,text in rows:
            if not self.bot.privacy.valid(user):
                with self.db:self.db.execute("UPDATE broadcast_recipients SET state='cancelled' WHERE job=? AND user_id=?",(job,user))
                continue
            if not self.allowed(actor):
                with self.db:self.db.execute("UPDATE broadcast_recipients SET state='cancelled' WHERE job=? AND state='pending'",(job,))
                continue
            with self.db:self.db.execute("UPDATE broadcast_recipients SET state='sending' WHERE job=? AND user_id=?",(job,user))
            state='sent'
            try:self.bot.api('sendMessage',chat_id=user,text=text)
            except urllib.error.HTTPError as error:
                state='failed'
                if error.code==429:
                    try:delay=int(json.loads(error.read()).get('parameters',{}).get('retry_after',5))
                    except Exception:delay=5
                    self.retry_at=time.time()+max(1,delay);state='pending'
            except Exception:state='unknown'
            with self.db:self.db.execute('UPDATE broadcast_recipients SET state=? WHERE job=? AND user_id=?',(state,job,user))
            if state=='pending':break
            time.sleep(.05)
    def status(self,actor):
        if not self.allowed(actor):self.send(actor,'Ruxsat yo‘q.');return
        rows=self.db.execute('SELECT id FROM broadcasts WHERE actor=? ORDER BY rowid DESC LIMIT 5',(actor,)).fetchall()
        text='📊 Oxirgi yuborishlar\n'
        for (job,) in rows:
            counts=dict(self.db.execute('SELECT state,COUNT(*) FROM broadcast_recipients WHERE job=? GROUP BY state',(job,)))
            text+='\n'+job+': '+', '.join({'sent':'Yuborildi','pending':'Navbatda','unknown':'Natija noma’lum','failed':'Yuborilmadi','cancelled':'Bekor qilindi','sending':'Yuborilmoqda'}[k]+' '+str(v) for k,v in counts.items())
        self.send(actor,text if rows else text+'\nHali yuborilmagan.')
