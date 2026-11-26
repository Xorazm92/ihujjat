"""Immutable generated documents, private history and Telegram channel receipts."""
import json
import secrets
import time
import urllib.error
from datetime import datetime,timezone,timedelta
from accounts import identity
from companies import ROLES,mappings
from billing import InsufficientFunds

TZ=timezone(timedelta(hours=5))

class ArchiveStore:
    def __init__(self,connection):
        self.db=connection
        self.db.execute('''CREATE TABLE IF NOT EXISTS generated_documents (
            seq INTEGER PRIMARY KEY AUTOINCREMENT, owner INTEGER NOT NULL, request_key TEXT NOT NULL,
            document_id TEXT UNIQUE, title TEXT NOT NULL, template_id TEXT NOT NULL, created_at TEXT NOT NULL,
            filename TEXT NOT NULL, docx BLOB NOT NULL, answers TEXT NOT NULL, firm TEXT NOT NULL,
            channel_id INTEGER, message_id INTEGER, file_id TEXT, archive_state TEXT NOT NULL,
            delivery_state TEXT NOT NULL, UNIQUE(owner,request_key))''')
        self.db.execute('CREATE INDEX IF NOT EXISTS document_owner ON generated_documents(owner,seq)');self.db.commit()
        if 'erased_at' not in {row[1] for row in self.db.execute('PRAGMA table_info(generated_documents)')}:
            self.db.execute('ALTER TABLE generated_documents ADD COLUMN erased_at TEXT');self.db.commit()
    def channel(self):
        row=self.db.execute("SELECT value FROM access_settings WHERE key='archive_channel'").fetchone()
        return json.loads(row[0]) if row else None
    def bind_channel(self,actor,access,chat_id,title):
        if not access.is_owner(actor):raise PermissionError('Faqat owner uchun')
        with self.db:self.db.execute("INSERT OR REPLACE INTO access_settings VALUES ('archive_channel',?)",(json.dumps({'id':chat_id,'title':title},ensure_ascii=False),))
    def row(self,seq,owner=None):
        query='SELECT * FROM generated_documents WHERE seq=? AND erased_at IS NULL';args=[seq]
        if owner is not None:query+=' AND owner=?';args.append(owner)
        cursor=self.db.execute(query,args);row=cursor.fetchone()
        return dict(zip([col[0] for col in cursor.description],row)) if row else None
    def create(self,owner,request_key,title,template_id,filename,docx,answers,firm):
        prior=self.db.execute('SELECT seq FROM generated_documents WHERE owner=? AND request_key=?',(owner,request_key)).fetchone()
        if prior:return self.row(prior[0],owner)
        created=datetime.now(TZ);state='pending' if self.channel() else 'unconfigured'
        with self.db:
            cur=self.db.execute('''INSERT INTO generated_documents (owner,request_key,title,template_id,created_at,filename,docx,answers,firm,archive_state,delivery_state)
                VALUES (?,?,?,?,?,?,?,?,?,?,?)''',(owner,request_key,title,template_id,created.isoformat(),filename,docx,json.dumps(answers,ensure_ascii=False),json.dumps(firm,ensure_ascii=False),state,'pending'))
            seq=cur.lastrowid;ident=f'HJ-{created.year}-{seq:06d}'
            self.db.execute('UPDATE generated_documents SET document_id=?,filename=? WHERE seq=?',(ident,ident+'_'+filename,seq))
        return self.row(seq,owner)
    def update(self,seq,**values):
        allowed={'channel_id','message_id','file_id','archive_state','delivery_state'}
        if not values or not set(values)<=allowed:raise ValueError('Archive update field invalid')
        with self.db:self.db.execute('UPDATE generated_documents SET '+','.join(key+'=?' for key in values)+' WHERE seq=?',list(values.values())+[seq])
    def owned(self,owner):
        cursor=self.db.execute('SELECT seq,document_id,title,created_at,archive_state FROM generated_documents WHERE owner=? AND erased_at IS NULL ORDER BY seq DESC',(owner,))
        return [dict(zip([c[0] for c in cursor.description],row)) for row in cursor]
    def queue(self):
        cursor=self.db.execute("SELECT seq,document_id,archive_state FROM generated_documents WHERE archive_state!='archived' AND erased_at IS NULL ORDER BY seq DESC LIMIT 20")
        return [dict(zip([c[0] for c in cursor.description],row)) for row in cursor]

class ArchiveService:
    def __init__(self,bot,store):self.bot,self.store=bot,store
    def caption(self,row):
        firm=json.loads(row['firm']);name=firm.get('name','');role=firm.get('role','')
        role=next((title for key,title,_ in ROLES if key==role),role)
        text=(row['document_id']+'\n'+row['title'][:200]+'\nSana: '+datetime.fromisoformat(row['created_at']).strftime('%d.%m.%Y %H:%M')+
                ('\nFirma: '+name[:150] if name else '')+('\nTaraf: '+role[:80] if role else '')+'\nTuzuvchi ID: '+str(row['owner']))
        for title,party in list(firm.get('parties',{}).items())[:2]:text+='\n'+title+': '+party[:150]
        return text[:1024]
    def archive_one(self,row,force=False):
        if row['archive_state']=='archived':return row
        channel=self.store.channel()
        if not channel:return row
        # After a network interruption Telegram may already have the message.
        # An explicit owner confirmation is required before repeating such uploads.
        if row['archive_state'] in {'uploading','unknown'} and not force:return row
        channel_id=(row['channel_id'] or channel['id']) if row['archive_state'] in {'uploading','unknown'} else channel['id']
        self.store.update(row['seq'],archive_state='uploading',channel_id=channel_id)
        try:
            response=self.bot.send_document(channel_id,row['docx'],row['filename'],caption=self.caption(row))
            message_id=response['message_id'];file_id=response['document']['file_id']
            self.store.update(row['seq'],archive_state='archived',message_id=message_id,file_id=file_id)
        except Exception as error:
            state='failed' if isinstance(error,urllib.error.HTTPError) and 400<=error.code<500 else 'unknown'
            self.store.update(row['seq'],archive_state=state)
        return self.store.row(row['seq'])
    def deliver(self,row):
        reservation=self.bot.billing.reservation(row['owner'],row['request_key'])
        if reservation and reservation['state']!='settled':self.bot.billing.reserve(row['owner'],row['request_key'])
        if row['archive_state']=='archived' and row['message_id']:
            try:
                self.bot.api('copyMessage',chat_id=row['owner'],from_chat_id=row['channel_id'],message_id=row['message_id'],caption=self.caption(row))
                return self.delivery_success(row)
            except Exception as error:
                if not isinstance(error,urllib.error.HTTPError) or not 400<=error.code<500:
                    return self.delivery_failed(row)
        if row['file_id']:
            try:
                self.bot.api('sendDocument',chat_id=row['owner'],document=row['file_id'],caption=self.caption(row))
                return self.delivery_success(row)
            except Exception as error:
                if not isinstance(error,urllib.error.HTTPError) or not 400<=error.code<500:
                    return self.delivery_failed(row)
        try:
            response=self.bot.send_document(row['owner'],row['docx'],row['filename'],caption=self.caption(row))
            if isinstance(response,dict) and response.get('document',{}).get('file_id'):self.store.update(row['seq'],file_id=response['document']['file_id'])
            return self.delivery_success(row)
        except Exception:
            return self.delivery_failed(row)
    def delivery_success(self,row):
        if self.bot.billing.reservation(row['owner'],row['request_key']):self.bot.billing.settle(row['owner'],row['request_key'],row['seq'])
        else:self.store.update(row['seq'],delivery_state='delivered')
        return True
    def delivery_failed(self,row):
        self.bot.billing.release(row['owner'],row['request_key']);self.store.update(row['seq'],delivery_state='unknown');return False
    def finish(self,owner,data,filename,session,title,template_id,fields=None):
        prior=self.store.db.execute('SELECT seq FROM generated_documents WHERE owner=? AND request_key=?',(owner,session['request_key'])).fetchone()
        if prior and self.store.row(prior[0])['delivery_state']=='delivered':return self.store.row(prior[0],owner)
        self.bot.billing.reserve(owner,session['request_key'])
        firm={key:session.get('company',{}).get(key,'') for key in ['id','name','stir']}
        firm['role']=session.get('company_role','')
        firm['parties']={group['title']:session['answers'][ident] for group in mappings(fields or []).values() for ident,key in group['fields'].items() if key=='name' and session['answers'].get(ident)}
        row=self.store.create(owner,session['request_key'],title,template_id,filename,data,session['answers'],firm)
        row=self.archive_one(row)
        if row['delivery_state']!='delivered':self.deliver(row)
        return self.store.row(row['seq'],owner)

class ArchiveFlow:
    def __init__(self,bot,store):self.bot,self.store,self.sessions=bot,store,{}
    def send(self,chat,text,rows=None):
        self.bot.api('sendMessage',chat_id=chat,text=text,reply_markup={'inline_keyboard':rows or [[{'text':'🏠 Asosiy menyu','callback_data':'home'}]]})
    def action(self,s,action,value='0'):return f"arc:{s['nonce']}:{action}:{value}"
    def listing(self,actor,page=0):
        docs=self.store.owned(actor);count=max(1,(len(docs)+4)//5)
        if not 0<=page<count:return
        s={'kind':'history','nonce':secrets.token_hex(4),'expires':time.time()+3600};self.sessions[actor]=s
        text='📁 Hujjatlarim\n\n';rows=[]
        for row in docs[page*5:page*5+5]:
            text+=row['document_id']+' · '+row['title'][:200]+'\n'+datetime.fromisoformat(row['created_at']).strftime('%d.%m.%Y %H:%M')+'\n\n'
            rows.append([{'text':'📄 '+row['document_id'],'callback_data':self.action(s,'open',str(row['seq']))}])
        text+=f'Jami {len(docs)} ta hujjat.' if docs else 'Hali hujjat yaratilmagan. Tasdiqlangan yangi hujjatlar shu yerga saqlanadi.'
        nav=[]
        if page:nav.append({'text':'◀️ Oldingi','callback_data':self.action(s,'page',str(page-1))})
        if page+1<count:nav.append({'text':'Keyingi ▶️','callback_data':self.action(s,'page',str(page+1))})
        if nav:rows.append(nav)
        rows.append([{'text':'🏠 Asosiy menyu','callback_data':'home'}]);self.send(actor,text,rows)
    def card(self,actor,seq):
        row=self.store.row(seq,actor)
        if not row:self.send(actor,'Hujjat topilmadi yoki sizga tegishli emas.');return
        s={'kind':'history','nonce':secrets.token_hex(4),'expires':time.time()+3600};self.sessions[actor]=s
        states={'archived':'Kanalga saqlangan','unconfigured':'Kanal hali ulanmagan','pending':'Arxivlash kutilmoqda','uploading':'Yuklash tasdiqlanmagan','unknown':'Yuklash tasdiqlanmagan','failed':'Kanalga yuklanmagan'}
        reservation=self.bot.billing.reservation(actor,row['request_key'])
        fee='\nQayta yuklash bepul.' if not reservation or reservation['state']=='settled' else '\nBirinchi muvaffaqiyatli yuborish hali tasdiqlanmagan. Yuklanganda bepul imkoniyat yoki 1 000 Ucoin ishlatiladi.'
        if reservation and reservation['kind']=='special':fee='\nMaxsus bo‘lim hujjati. Yuborish va qayta yuklash bepul.'
        self.send(actor,row['document_id']+'\n'+row['title']+'\n\nArxiv: '+states[row['archive_state']]+fee,[[{'text':'⬇️ Wordni yuklash','callback_data':self.action(s,'download',str(seq))}],[{'text':'⬅️ Hujjatlarim','callback_data':'history'}]])
    def channel_home(self,actor):
        self.sessions.pop(actor,None);channel=self.store.channel()
        text='🗄 Arxiv kanali\n\n'+(channel['title']+'\nID: '+str(channel['id']) if channel else 'Kanal ulanmagan.')
        self.send(actor,text,[[{'text':'🔗 Kanal ulash','callback_data':'archive:bind'},{'text':'⏳ Arxiv navbati','callback_data':'archive:queue'}],[{'text':'⬅️ Owner paneli','callback_data':'owner'}]])
    def handle(self,update):
        for owner in list(self.sessions):
            if self.sessions[owner]['expires']<time.time():del self.sessions[owner]
        cb=update.get('callback_query');msg=cb.get('message',{}) if cb else update.get('message',{})
        chat=msg.get('chat',{}).get('id');actor=identity(update);data=cb.get('data','') if cb else '';value=msg.get('text','').strip() if not cb else ''
        command=value.split()[0].split('@')[0] if value else ''
        if command in {'/owner','/admin','/id'}:
            if command!='/id':self.sessions.pop(chat,None)
            return False
        if data in {'home','documents','admin','owner','profile','companies','search'} or data.startswith(('section:','doc:start:','lease:start')) or command in {'/start','/menu','/cancel'}:
            s=self.sessions.pop(chat,None)
            if command=='/cancel' and s:self.send(chat,'Arxiv sozlash bekor qilindi.');return True
            return False
        if command=='/history':data='history'
        relevant=data=='history' or data.startswith(('archive:','arc:')) or chat in self.sessions
        if not relevant:return False
        if actor is None:self.send(chat,'Hujjatlar va arxiv uchun botning shaxsiy chatiga o‘ting.');return True
        if data.startswith('archive:') and not self.bot.accounts.is_owner(actor):self.send(actor,'Faqat owner uchun.');return True
        if data.startswith('archive:'):
            account=self.bot.account.sessions.get(actor,{})
            if self.bot.account.busy(actor) or actor in self.bot.upload.sessions or account.get('mode') in {'question','review'}:
                self.send(actor,'Avval joriy to‘ldirishni tugating yoki /cancel bosing.');return True
            self.bot.account.sessions.pop(actor,None);self.bot.profile.sessions.pop(actor,None);self.bot.search.sessions.pop(actor,None)
        if data=='history':
            if self.bot.account.busy(actor) or actor in self.bot.upload.sessions:self.send(actor,'Avval joriy to‘ldirishni tugating yoki /cancel bosing.');return True
            self.bot.search.sessions.pop(actor,None);self.bot.profile.sessions.pop(actor,None);self.bot.account.sessions.pop(actor,None)
            self.listing(actor);return True
        if data=='archive:home':
            if self.bot.account.busy(actor) or actor in self.bot.upload.sessions:self.send(actor,'Avval joriy to‘ldirishni tugating yoki /cancel bosing.');return True
            self.bot.account.sessions.pop(actor,None);self.channel_home(actor);return True
        if data=='archive:bind':
            self.sessions[actor]={'kind':'bind','mode':'input','nonce':secrets.token_hex(4),'expires':time.time()+3600}
            self.send(actor,'Botni kanalga admin qiling va xabar joylash huquqini bering.\n\nKanalning -100… ID’si yoki @username’ini yozing, yoki kanaldagi xabarni forward qiling.',[[{'text':'Bekor qilish','callback_data':'archive:home'}]]);return True
        if data=='archive:queue':
            s={'kind':'queue','nonce':secrets.token_hex(4),'expires':time.time()+3600};self.sessions[actor]=s
            pending=self.store.queue();rows=[[{'text':r['document_id'],'callback_data':self.action(s,'retrycheck',str(r['seq']))}] for r in pending]
            rows.append([{'text':'⬅️ Arxiv kanali','callback_data':'archive:home'}]);self.send(actor,'⏳ Arxivlanmagan hujjatlar\n\n'+('\n'.join(r['document_id']+' · '+r['archive_state'] for r in pending) if pending else 'Navbat bo‘sh.'),rows);return True
        s=self.sessions.get(actor)
        if cb and data.startswith('arc:'):
            parts=data.split(':')
            if not s or len(parts)!=4 or parts[1]!=s['nonce']:self.send(actor,'Tugma eskirgan. Bo‘limni qayta oching.');return True
            action,target=parts[2:]
            if s['kind']!='history' and not self.bot.accounts.is_owner(actor):self.sessions.pop(actor,None);self.send(actor,'Faqat owner uchun.');return True
            if s['kind']=='history' and target.isdigit():
                if action=='page':self.listing(actor,int(target))
                elif action=='open':self.card(actor,int(target))
                elif action=='download':
                    row=self.store.row(int(target),actor)
                    if not row:self.send(actor,'Hujjat sizga tegishli emas.');return True
                    try:
                        if not self.bot.archiver.deliver(row):self.send(actor,'Hujjat saqlangan, lekin yuborish tasdiqlanmadi. Telegramdagi faylni tekshirib, kerak bo‘lsa qayta yuklang.')
                    except InsufficientFunds as error:self.send(actor,str(error),[[{'text':'💳 Hisobim','callback_data':'wallet'}]])
            elif action=='bindconfirm' and s['kind']=='bind' and s['mode']=='review':
                try:
                    channel=self.check_channel(s['channel']['id']);self.store.bind_channel(actor,self.bot.accounts,channel['id'],channel['title']);self.channel_home(actor)
                except Exception:self.send(actor,'Kanal huquqini qayta tekshirib bo‘lmadi. Bot adminligini tekshiring.')
            elif action=='retrycheck' and s['kind']=='queue' and target.isdigit():
                row=self.store.row(int(target))
                if row:
                    s.update(kind='retry',seq=row['seq'],nonce=secrets.token_hex(4))
                    warning='\nOldingi yuklash tasdiqlanmagan: kanalda shu ID borligini tekshiring, qayta urinish nusxa yaratishi mumkin.' if row['archive_state'] in {'unknown','uploading'} else ''
                    self.send(actor,row['document_id']+' ni kanalga qayta yuklaysizmi?'+warning,[[{'text':'✅ Qayta yuklash','callback_data':self.action(s,'retryconfirm')}],[{'text':'Bekor qilish','callback_data':'archive:home'}]])
            elif action=='retryconfirm' and s['kind']=='retry':
                row=self.bot.archiver.archive_one(self.store.row(s['seq']),force=True);self.sessions.pop(actor,None)
                self.send(actor,row['document_id']+' · '+row['archive_state'],[[{'text':'⬅️ Arxiv kanali','callback_data':'archive:home'}]])
            return True
        if s and not cb:
            if s['kind']=='bind' and s['mode']=='input':
                if not self.bot.accounts.is_owner(actor):self.sessions.pop(actor,None);self.send(actor,'Faqat owner uchun.');return True
                origin=msg.get('forward_origin',{});forward=origin.get('chat',{}) if origin.get('type')=='channel' else msg.get('forward_from_chat',{})
                target=forward.get('id') or value
                if isinstance(target,str) and target.lstrip('-').isdigit():target=int(target)
                try:channel=self.check_channel(target)
                except Exception:self.send(actor,'Kanal topilmadi yoki botda xabar joylash huquqi yo‘q. ID va admin huquqlarini tekshiring.');return True
                s.update(channel=channel,mode='review',nonce=secrets.token_hex(4))
                self.send(actor,channel['title']+'\nID: '+str(channel['id'])+'\n\nShu kanalni arxiv sifatida ulaysizmi?',[[{'text':'✅ Shu kanalni ulash','callback_data':self.action(s,'bindconfirm')}],[{'text':'Bekor qilish','callback_data':'archive:home'}]])
            elif s['kind']=='bind':self.send(actor,'Kanalni ulash yoki bekor qilish tugmasini bosing.')
            else:return False
            return True
        return False
    def check_channel(self,target):
        channel=self.bot.api('getChat',chat_id=target)
        me=self.bot.api('getMe');member=self.bot.api('getChatMember',chat_id=channel['id'],user_id=me['id'])
        if channel['type']!='channel' or member['status'] not in {'administrator','creator'} or not (member.get('can_post_messages') or member['status']=='creator'):raise ValueError('Kanal huquqi yo‘q')
        return {'id':channel['id'],'title':channel.get('title','Arxiv')}
