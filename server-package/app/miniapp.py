from display_names import display_title
"""Authenticated lease pilot. HTTP only queues; the polling bot delivers Word."""
import hashlib
import hmac
import json
import secrets
import time
from urllib.parse import parse_qsl
from lease import FIELDS, OPTIONAL, NUMERIC, validate, full_answers, make_docx
from companies import mappings,autofill
from billing import InsufficientFunds

TITLE='Shirkat yerto‘lasini ijaraga berish shartnomasi'

def telegram_user(raw,token,now=None):
    if not isinstance(raw,str) or len(raw)>16000:raise PermissionError('Telegram orqali qayta oching.')
    pairs=parse_qsl(raw,keep_blank_values=True,strict_parsing=True)
    data=dict(pairs)
    if len(data)!=len(pairs):raise PermissionError('Telegram ma’lumoti noto‘g‘ri.')
    signature=data.pop('hash','')
    secret=hmac.new(b'WebAppData',token.encode(),hashlib.sha256).digest()
    expected=hmac.new(secret,'\n'.join(k+'='+data[k] for k in sorted(data)).encode(),hashlib.sha256).hexdigest()
    if not hmac.compare_digest(signature,expected):raise PermissionError('Telegram tasdig‘i noto‘g‘ri.')
    age=(time.time() if now is None else now)-int(data.get('auth_date','0'))
    if not -30<=age<=3600:raise PermissionError('Sessiya tugagan. Botdan qayta oching.')
    user=json.loads(data.get('user','{}'));ident=user.get('id')
    if type(ident) is not int or not 0<ident<2**63:raise PermissionError('Telegram foydalanuvchisi topilmadi.')
    return ident

class MiniApp:
    def __init__(self,bot):
        self.bot,self.db=bot,bot.companies.db
        self.db.execute('''CREATE TABLE IF NOT EXISTS mini_requests(id TEXT PRIMARY KEY,owner INTEGER NOT NULL,expires REAL NOT NULL,state TEXT NOT NULL,payload TEXT,result TEXT NOT NULL DEFAULT '')''');self.db.commit()
    def spec(self,ident='2703',owner=None):
        if str(ident).startswith('sp_'):return self.bot.special.spec(str(ident),owner)
        from types import SimpleNamespace
        if str(ident)=='2703':return SimpleNamespace(id='2703',title=TITLE,fields=FIELDS,optional=OPTIONAL,validate=validate,make_docx=make_docx,ready=True,filename='Yertola_ijara_shartnomasi.docx')
        from template_engine import TemplateSpec
        ident=str(ident)
        try:spec=self.bot.customs.spec(ident) if self.bot.customs.get(ident) else TemplateSpec(ident)
        except (ValueError,FileNotFoundError):raise ValueError('Hujjat topilmadi.') from None
        if not spec.ready:raise ValueError('Bu hujjat hali to‘ldirishga tayyor emas.')
        spec.filename='Hujjat_'+ident+'.docx'
        return spec
    def context(self,owner,ident):
        state,payload,result,expires=self.row(owner,ident)
        if expires<time.time() and state=='draft':raise ValueError('Sessiya tugagan.')
        return self.spec(json.loads(payload or '{}').get('template_id','2703'),owner)
    def create(self,owner,template_id='2703'):
        self.bot.privacy.require(owner)
        self.spec(template_id,owner)
        active=self.db.execute("SELECT id FROM mini_requests WHERE owner=? AND state IN ('queued','processing') LIMIT 1",(owner,)).fetchone()
        if active:raise ValueError('Oldingi hujjat hali tayyorlanmoqda. Bot chatini tekshiring.')
        ident=secrets.token_hex(16)
        with self.db:self.db.execute("INSERT INTO mini_requests(id,owner,expires,state,payload) VALUES (?,?,?,'draft',?)",(ident,owner,time.time()+3600,json.dumps({'template_id':str(template_id)})))
        return ident
    def bootstrap(self,owner,template_id='2703'):
        self.bot.privacy.require(owner)
        if not self.bot.billing.has_wallet(owner):raise PermissionError('Avval botda /start bosing.')
        spec=self.spec(template_id,owner)
        return {'request_id':self.create(owner,template_id),'template_id':spec.id,'title':display_title(spec.id,spec.title),'fields':[dict(id=f['id'],label=f.get('prompt',f.get('label','')),optional=f['id'] in spec.optional,digits=NUMERIC.get(f['id']) if spec.id=='2703' else None,choices=f.get('choices',[])) for f in spec.fields],
                'customer_paste':bool(getattr(spec,'special',False)),
                'issuers':spec.issuer_options() if hasattr(spec,'issuer_options') else [],'issuer_id':getattr(spec,'issuer','') or '',
                'companies':[] if getattr(spec,'special',False) else [{'id':c['id'],'name':c['name'],'stir':c['stir']} for c in self.bot.companies.list(owner)],
                'roles':[{'id':key,'label':value['title']} for key,value in mappings(spec.fields).items()], 'wallet':dict(self.bot.billing.summary(owner),special_free=bool(getattr(spec,'special',False)))}
    def row(self,owner,ident):
        row=self.db.execute('SELECT state,payload,result,expires FROM mini_requests WHERE owner=? AND id=?',(owner,ident)).fetchone()
        if not row:raise PermissionError('Hujjat sessiyasi topilmadi.')
        return row
    def extract(self,owner,request_id,text):
        from requisites import parse_requisites,CUSTOMER_LABELS
        spec=self.context(owner,request_id)
        if not getattr(spec,'special',False):raise ValueError('Bu shaklda buyurtmachi matni qabul qilinmaydi.')
        found,warnings=parse_requisites(text);answers={}
        for key,value in found.items():
            if not any(f['id']==key for f in spec.fields):continue
            try:answers[key]=spec.validate(key,value)
            except ValueError:warnings.append(CUSTOMER_LABELS[key]+' qiymatini qo‘lda tekshiring.')
        return {'answers':answers,'warnings':warnings,'missing':[CUSTOMER_LABELS[k] for k in CUSTOMER_LABELS if k not in answers]}
    def fill(self,owner,company_id,role,template_id='2703'):
        spec=self.spec(template_id,owner)
        if not company_id:return {},{}
        if getattr(spec,'special',False):raise ValueError('Buyurtmachi rekvizitlarini matndan yoki qo‘lda kiriting.')
        company=self.bot.companies.get(owner,company_id)
        if not company:raise PermissionError('Firma topilmadi.')
        if role not in mappings(spec.fields):raise ValueError('Firma tarafini tanlang.')
        return autofill(spec.fields,company,role,spec.validate),company
    def normalized(self,owner,payload):
        spec=self.context(owner,payload['request_id'])
        answers=payload.get('answers',{})
        if not isinstance(answers,dict) or any(type(v) is not str for v in answers.values()):raise ValueError('Maydonlar noto‘g‘ri.')
        self.fill(owner,payload.get('company_id',''),payload.get('role',''),spec.id)
        errors={};clean={}
        if hasattr(spec,'for_issuer'):
            try:spec.for_issuer(payload.get('issuer_id','') or getattr(spec,'issuer',None))
            except ValueError:errors['issuer_id']='Ijrochi firmani tanlang.'
        for f in spec.fields:
            key=f['id']
            try:clean[key]=spec.validate(key,answers.get(key,'') or ('-' if key in spec.optional else ''))
            except ValueError as error:errors[key]=str(error)
        if not errors and hasattr(spec,'validate_complete'):
            try:spec.validate_complete(clean)
            except ValueError as error:errors[spec.fields[-1]['id']]=str(error)
        return clean,errors
    def submit(self,owner,payload):
        ident=payload.get('request_id','');state,prior,result,expires=self.row(owner,ident)
        if state!='draft':return {'state':state,'result':result}
        if expires<time.time():raise ValueError('Sessiya tugagan. Qayta oching.')
        answers,errors=self.normalized(owner,payload)
        if errors:return {'state':'invalid','errors':errors}
        spec=self.context(owner,ident)
        _,company=self.fill(owner,payload.get('company_id',''),payload.get('role',''),spec.id)
        if hasattr(spec,'for_issuer'):spec=spec.for_issuer(payload.get('issuer_id','') or getattr(spec,'issuer',None))
        session={'template_id':spec.id,'answers':answers,'company':company,'company_role':payload.get('role',''),'request_key':('special:' if getattr(spec,'special',False) else 'mini:')+ident}
        with self.db:
            # Recheck inside the write transaction; one active job per user.
            self.db.execute('BEGIN IMMEDIATE')
            if self.db.execute("SELECT 1 FROM mini_requests WHERE owner=? AND state IN ('queued','processing') AND id!=?",(owner,ident)).fetchone():raise ValueError('Oldingi hujjat hali tayyorlanmoqda.')
            self.db.execute("UPDATE mini_requests SET state='queued',payload=? WHERE id=? AND owner=? AND state='draft'",(json.dumps(session,ensure_ascii=False),ident,owner))
        return {'state':'queued','result':'Word tayyorlanmoqda. Bot chatiga yuboriladi.'}
    def pending(self):return bool(self.db.execute("SELECT 1 FROM mini_requests WHERE state='queued' LIMIT 1").fetchone())
    def recover(self):
        with self.db:self.db.execute("UPDATE mini_requests SET state='unknown',result='Jarayon uzilgan. Botdagi Hujjatlarimni tekshiring. Hisob avtomatik qayta yechilmaydi.' WHERE state='processing'")
    def process(self):
        row=self.db.execute("SELECT id,owner,payload FROM mini_requests WHERE state='queued' ORDER BY rowid LIMIT 1").fetchone()
        if not row:return
        ident,owner,payload=row;session=json.loads(payload);key=session['request_key']
        with self.db:self.db.execute("UPDATE mini_requests SET state='processing' WHERE id=?",(ident,))
        try:
            self.bot.privacy.require(owner)
            spec=self.spec(session.get('template_id','2703'),owner)
            self.bot.billing.reserve(owner,key)
            data=spec.make_for(owner,key,session['answers']) if hasattr(spec,'make_for') else spec.make_docx(session['answers'])
            self.bot.privacy.require(owner)
            record=self.bot.archiver.finish(owner,data,spec.filename,session,spec.title,spec.id,spec.fields)
            state='done' if record['delivery_state']=='delivered' else 'unknown'
            result=record['document_id']+(' — Word bot chatiga yuborildi.' if state=='done' else ' — Hujjat saqlandi. Botdagi Hujjatlarimni tekshiring.')
        except InsufficientFunds as error:state,result='failed',str(error)
        except Exception:
            self.bot.billing.release(owner,key);state,result='unknown','Yaratish yoki yuborish tasdiqlanmadi. Botdagi Hujjatlarimni tekshiring.'
        with self.db:self.db.execute('UPDATE mini_requests SET state=?,result=? WHERE id=?',(state,result,ident))
        if self.bot.privacy.enabled():
            with self.db:self.db.execute('UPDATE mini_requests SET payload=? WHERE id=?',(json.dumps({'template_id':session.get('template_id','2703')}),ident))
