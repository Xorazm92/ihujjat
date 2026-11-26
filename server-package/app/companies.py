"""Private per-user company records and conservative requisite matching."""
import json
import re
import secrets
import sqlite3
from search import normalize

FIELDS=[('name','Firma to‘liq nomi (MCHJ kabi huquqiy shakli bilan)',False),
        ('stir','STIR — 9 ta raqam',False),('address','Yuridik manzil',True),
        ('bank_name','Bank nomi va filiali',True),('account','Hisob raqami — 20 ta raqam',True),
        ('mfo','MFO — 5 ta raqam',True),('oked','OKED — 5 ta raqam',True),
        ('director','Rahbar F.I.Sh.',True),('position','Rahbar lavozimi',True),
        ('phone','Telefon raqami',True)]
LABELS={key:label for key,label,_ in FIELDS}

def validate(key,value):
    value=value.strip()
    optional=next(optional for ident,_,optional in FIELDS if ident==key)
    if optional and value=='-':return ''
    if not value or len(value)>500 or any(ord(c)<32 for c in value):
        raise ValueError('1–500 belgidan iborat javobni bitta qatorda yozing.')
    digits={'stir':9,'account':20,'mfo':5,'oked':5}.get(key)
    if digits:
        value=value.replace(' ','')
        if not re.fullmatch('[0-9]{%d}'%digits,value):raise ValueError(f'{digits} ta raqam kiriting.')
    return value

class CompanyStore:
    def __init__(self,path):
        self.db=sqlite3.connect(str(path),timeout=30)
        self.db.execute('PRAGMA journal_mode=WAL')
        self.db.execute('CREATE TABLE IF NOT EXISTS companies (id TEXT PRIMARY KEY, owner INTEGER NOT NULL, data TEXT NOT NULL)')
        self.db.commit()
    def list(self,owner):
        return [dict(json.loads(data),id=ident) for ident,data in self.db.execute('SELECT id,data FROM companies WHERE owner=? ORDER BY rowid',(owner,))]
    def get(self,owner,ident):
        row=self.db.execute('SELECT data FROM companies WHERE owner=? AND id=?',(owner,ident)).fetchone()
        return dict(json.loads(row[0]),id=ident) if row else None
    def save(self,owner,data,ident=None):
        clean={key:validate(key,data.get(key,'') or ('-' if optional else '')) for key,_,optional in FIELDS}
        if ident:
            if not self.get(owner,ident):raise ValueError('Firma topilmadi.')
            with self.db:self.db.execute('UPDATE companies SET data=? WHERE owner=? AND id=?',(json.dumps(clean,ensure_ascii=False),owner,ident))
        else:
            ident=secrets.token_hex(6)
            with self.db:self.db.execute('INSERT INTO companies VALUES (?,?,?)',(ident,owner,json.dumps(clean,ensure_ascii=False)))
        return ident
    def delete(self,owner,ident):
        with self.db:self.db.execute('DELETE FROM companies WHERE owner=? AND id=?',(owner,ident))

# A role must be explicit in the source field label. Asset/person/address fields
# and unlabeled requisites are not assigned to the company by guesswork.
ROLES=[
 ('landlord','Ijaraga beruvchi',r'ijar(?:a obyektini ijar)?aga beruvch|ijara beruvch'),
 ('tenant','Ijaraga oluvchi',r'ijar(?:a obyektini ijar)?aga oluvch|ijarga oluvch|ijarach'),
 ('buyer','Xaridor / sotib oluvchi',r'sotib oluvch|xaridor'),
 ('seller','Sotuvchi',r'sotuvch'),('customer','Buyurtmachi',r'buyurtmach'),
 ('executor','Ijrochi / xizmat ko‘rsatuvchi',r'ijroch|bajaruvch|xizmat korsatuvch'),('contractor','Pudratchi',r'pudratch'),
 ('employer','Ish beruvchi',r'ish beruvch'),
 ('supplier','Yetkazib beruvchi / ta’minotchi',r'(?:y)?etkazib beruvch|taminotch'),
 ('consumer','Iste’molchi',r'istemolch'),('lender','Qarz beruvchi',r'qarz beruvch'),
 ('borrower','Qarz oluvchi',r'qarz oluvch|qarzdor'),
 ('lessor','Lizing beruvchi',r'lizing beruvch'),('lessee','Lizing oluvchi',r'lizing oluvch'),
 ('claimant','Da’vogar',r'davogar'),('defendant','Javobgar',r'javobgar'),
 ('applicant','Ariza / talabnoma beruvchi',r'talabnoma beruvch|iltimosnoma beruvch|shikoyat beruvch|arizachi'),
 ('party1','Birinchi taraf',r'birinchi taraf'),('party2','Ikkinchi taraf',r'ikkinchi taraf'),
 ('insurer','Sug‘urtalovchi',r'sugurtalovch|sugurta kompaniya'),
 ('insured','Sug‘urta qildiruvchi',r'sugurta qildiruvch'),
 ('pledger','Garovga qo‘yuvchi',r'garovga qoyuvch'),('pledgee','Garovga oluvchi',r'garovga oluvch'),
 ('farm','Fermer xo‘jaligi',r'fermer xojali'),('cluster','Klaster',r'klaster'),
 ('manager','Ishonchli boshqaruvchi',r'ishonchli boshqaruvch'),
 ('founder','Boshqaruv muassisi',r'boshqaruv muassisi'),
 ('company','Hujjatdagi tashkilot',r'^(?:tashkilot|korxona|firma)(?:ning| rahbari| nomi| manzili)'),
]

def requisite(label):
    text=normalize(label)
    if 'nomidan' in text:return None
    if 'nomi' in text and 'rahbar' in text and ('f i' in text or 'familiya' in text):return 'name_director'
    if 'stir' in text:return 'stir'
    if 'mfo' in text or 'bank kodi' in text:return 'mfo'
    if 'oked' in text:return 'oked'
    if 'bank' in text and 'nom' in text:return 'bank_name'
    if re.search(r'hisob\s*raqam|hisobraqam',text) and not any(w in text for w in ['summa','saqlan','miqdor','shaxsiy']):return 'account'
    if 'yuridik manzil' in text:return 'address'
    if 'manzili' in text and not any(w in text for w in ['joylashgan','obyekt','bank']):return 'address_candidate'
    if 'telefon' in text or 'aloqa raqami' in text:return 'phone'
    if any(w in text for w in ['rahbar','direktor','rais']):
        fio='f i' in text or 'familiya' in text
        if 'lavozim' in text:return 'position_director' if fio else 'position'
        if fio:return 'director'
    if 'nom' in text and any(w in text for w in ['tashkilot','korxona','firma','shirkat','kompaniya','xojalik','yuridik shaxs']):
        if not any(w in text for w in ['hujjat','mahsulot','tolov','nizom','ustav','faoliyat']):return 'name'
    if 'ish beruvchi' in text and 'toliq nomi' in text:return 'name'
    return None

def mappings(fields):
    groups={}
    for field in fields:
        if field.get('choices'):continue
        text=normalize(field['label']);key=requisite(field['label'])
        if not key:continue
        # Addressee officials, representatives and personal addresses stay manual.
        if any(w in text for w in ['ariza kiritilayotgan','murojaat qilinayotgan','notarius','vakil','pasport','yashash']):continue
        for role,title,pattern in ROLES:
            if re.search(pattern,text):
                groups.setdefault(role,{'title':title,'fields':{}})['fields'][field['id']]=key
                if any(w in text for w in ['tashkilot','korxona','yuridik shaxs','shirkat','kompaniya','rahbar','direktor','ish beruvchi']):groups[role]['corporate']=True
                break
    for group in groups.values():
        corporate=any(key in {'name','name_director','stir','account'} for key in group['fields'].values())
        group['fields']={ident:('address' if key=='address_candidate' else key)
                         for ident,key in group['fields'].items() if key!='address_candidate' or corporate}
    groups={role:group for role,group in groups.items() if group['fields'] and (group.get('corporate') or any(k in {'name','name_director','stir','account'} for k in group['fields'].values()))}
    return groups

def autofill(fields,company,role,validator):
    group=mappings(fields).get(role,{'fields':{}})
    answers={}
    for ident,key in group['fields'].items():
        if key=='position_director':
            value=(company.get('position','')+' '+company.get('director','')).strip() if company.get('position') and company.get('director') else ''
        elif key=='name_director':
            value=company['name']+', '+company['director'] if company.get('name') and company.get('director') else ''
        else:value=company.get(key,'')
        if value:
            try:answers[ident]=validator(ident,value)
            except ValueError:pass
    return answers
