"""Admin-uploaded DOCX templates, stored outside the distributable."""
import io
import json
import re
import secrets
import zipfile
from datetime import datetime,timezone
from lxml import etree
from search import SearchIndex,tokens

W='http://schemas.openxmlformats.org/wordprocessingml/2006/main'
NS={'w':W}
MARKER=re.compile(r'\{\{([^{}]+)\}\}')
MAX_FILE=5*1024*1024

def paragraphs(tree):
    for p in tree.xpath('//w:p',namespaces=NS):
        nodes=[t for t in p.xpath('.//w:t',namespaces=NS) if next(t.iterancestors('{'+W+'}p'),None) is p]
        if nodes:yield nodes

def read_package(data):
    if not data or len(data)>MAX_FILE:raise ValueError('Word fayli 5 MB dan oshmasin.')
    try:
        archive=zipfile.ZipFile(io.BytesIO(data));infos=archive.infolist();names=archive.namelist()
        if any(n.startswith('/') or '\\' in n or '..' in n.split('/') for n in names):raise ValueError('DOCX ichki tuzilishi noto‘g‘ri.')
        if len(infos)>500 or sum(i.file_size for i in infos)>30*1024*1024:raise ValueError('Word fayli juda katta yoki murakkab.')
        if len(names)!=len(set(names)) or 'word/document.xml' not in names:raise ValueError('Fayl haqiqiy DOCX shablon emas.')
        if any('vbaproject' in n.lower() or n.startswith('word/embeddings/') for n in names):raise ValueError('Makros yoki ichki dastur obyektli fayl qo‘llanmaydi. Oddiy DOCX yuboring.')
        trees={}
        for name in names:
            if re.fullmatch(r'word/(?:document|header\d+|footer\d+|footnotes|endnotes)\.xml',name):
                trees[name]=etree.fromstring(archive.read(name),etree.XMLParser(resolve_entities=False,no_network=True))
        return archive,trees
    except (zipfile.BadZipFile,etree.XMLSyntaxError,RuntimeError,KeyError):raise ValueError('DOCX faylini o‘qib bo‘lmadi.') from None

def analyze(data):
    archive,trees=read_package(data);fields=[];by_label={};body=[]
    for tree in trees.values():
        for nodes in paragraphs(tree):
            text=''.join(t.text or '' for t in nodes);body.append(text)
            matches=list(MARKER.finditer(text))
            remainder=MARKER.sub('',text)
            if '{{' in remainder or '}}' in remainder:raise ValueError('Maydon belgisini tekshiring: {{Maydon nomi}}. Belgi bitta abzats ichida bo‘lsin.')
            for match in matches:
                raw=' '.join(match[1].split());optional=raw.endswith('?');label=raw[:-1].strip() if optional else raw
                if not label or len(label)>120 or any(ord(c)<32 for c in label):raise ValueError('Maydon nomi 1–120 belgi bo‘lsin.')
                key=label.casefold()
                if key in by_label:
                    if by_label[key]['optional']!=optional:raise ValueError('Takroriy maydonlarda ? belgisi bir xil bo‘lsin.')
                else:
                    field={'id':str(len(fields)+1),'label':label,'prompt':label,'optional':optional}
                    fields.append(field);by_label[key]=field
    if not fields:raise ValueError('To‘ldiriladigan joylarni Wordda {{Maydon nomi}} bilan belgilang. Admin panelidagi namunadan foydalaning.')
    if len(fields)>80:raise ValueError('Bitta shablonda ko‘pi bilan 80 ta alohida maydon bo‘lsin.')
    return fields,'\n'.join(body)

def fill_docx(data,fields,values):
    archive,trees=read_package(data);lookup={f['label'].casefold():f['id'] for f in fields}
    for tree in trees.values():
        for nodes in paragraphs(tree):
            text=''.join(t.text or '' for t in nodes);matches=list(MARKER.finditer(text))
            offsets=[];pos=0
            for node in nodes:offsets.append(pos);pos+=len(node.text or '')
            # Replace right-to-left, preserving all runs and paragraph/table styles.
            for match in reversed(matches):
                label=' '.join(match[1].split()).removesuffix('?').strip().casefold();value=values[lookup[label]]
                start,end=match.span();first=next(i for i,node in enumerate(nodes) if offsets[i]<=start<offsets[i]+len(node.text or ''))
                last=next(i for i,node in enumerate(nodes) if offsets[i]<end<=offsets[i]+len(node.text or ''))
                if first==last:
                    node=nodes[first];node.text=(node.text or '')[:start-offsets[first]]+value+(node.text or '')[end-offsets[first]:]
                else:
                    nodes[first].text=(nodes[first].text or '')[:start-offsets[first]]+value
                    for i in range(first+1,last):nodes[i].text=''
                    nodes[last].text=(nodes[last].text or '')[end-offsets[last]:]
                nodes[first].set('{http://www.w3.org/XML/1998/namespace}space','preserve')
    output=io.BytesIO()
    with zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED) as result:
        for info in archive.infolist():
            content=etree.tostring(trees[info.filename],xml_declaration=True,encoding='UTF-8',standalone=True) if info.filename in trees else archive.read(info.filename)
            result.writestr(info,content)
    return output.getvalue()

class CustomSpec:
    def __init__(self,record):
        self.id,self.title=record['id'],record['title'];self.source='';self.fields=record['fields']
        self.data={'output_prefix':'Hujjat'};self.ready=True;self.optional={f['id'] for f in self.fields if f['optional']};self.by_id={f['id']:f for f in self.fields};self.docx=record['docx']
    def validate(self,ident,value):
        value=value.strip();label=' '.join(tokens(self.by_id[ident]['label']))
        if ident in self.optional and value=='-':return ''
        if not value or len(value)>500 or any(ord(c)<32 for c in value):raise ValueError('1–500 belgidan iborat javobni bitta qatorda yozing.')
        digits=9 if 'stir' in label else 5 if ('mfo' in label or 'oked' in label) else 20 if 'hisob raqam' in label and 'bank nom' not in label else None
        if digits:
            clean=value.replace(' ','')
            if not re.fullmatch('[0-9]{%d}'%digits,clean):raise ValueError(f'{digits} ta raqam kiriting.')
            return clean
        return value
    def make_docx(self,answers):
        values={f['id']:self.validate(f['id'],answers.get(f['id'],'') or ('-' if f['id'] in self.optional else '')) for f in self.fields}
        return fill_docx(self.docx,self.fields,values)

class CustomStore:
    def __init__(self,connection):
        self.db=connection
        self.db.execute('CREATE TABLE IF NOT EXISTS custom_templates (id TEXT PRIMARY KEY, node TEXT NOT NULL, title TEXT NOT NULL, fields TEXT NOT NULL, full_text TEXT NOT NULL, docx BLOB NOT NULL, author INTEGER NOT NULL, created_at TEXT NOT NULL)');self.db.commit()
    def list(self):
        return [dict(id=ident,node=node,title=title,fields=json.loads(fields),full_text=body,author=author) for ident,node,title,fields,body,author in self.db.execute('SELECT id,node,title,fields,full_text,author FROM custom_templates ORDER BY rowid')]
    def get(self,ident):
        row=self.db.execute('SELECT node,title,fields,full_text,docx,author FROM custom_templates WHERE id=?',(ident,)).fetchone()
        return dict(id=ident,node=row[0],title=row[1],fields=json.loads(row[2]),full_text=row[3],docx=row[4],author=row[5]) if row else None
    def publish(self,actor,access,node,title,docx,nodes):
        if not access.is_admin(actor):raise PermissionError('Admin huquqi talab qilinadi.')
        if node not in nodes or nodes[node]['children']:raise ValueError('Oxirgi hujjat bo‘limini tanlang.')
        if not title.strip() or len(title)>150 or any(ord(c)<32 for c in title):raise ValueError('Shablon nomi 1–150 belgi bo‘lsin.')
        fields,body=analyze(docx);ident=str(10**15+secrets.randbelow(9*10**15))
        with self.db:self.db.execute('INSERT INTO custom_templates VALUES (?,?,?,?,?,?,?,?)',(ident,node,title.strip(),json.dumps(fields,ensure_ascii=False),body,docx,actor,datetime.now(timezone.utc).isoformat()))
        return ident
    def spec(self,ident):
        record=self.get(ident)
        if not record:raise ValueError('Shablon topilmadi.')
        return CustomSpec(record)

def extend_index(base,store,nodes):
    index=SearchIndex.__new__(SearchIndex);index.documents=dict(base.documents)
    for record in store.list():
        node=record['node']
        if node not in nodes:continue
        path=[];current=node
        while current is not None:path.append(nodes[current]['title']);current=nodes[current]['parent']
        path=' → '.join(reversed(path));ident=record['id']
        def view(document_id,number,node=node):
            return custom_card(store,node,document_id)
        from display_names import display_title
        title=display_title(ident,record['title'])
        index.documents[ident]=dict(id=ident,title=title,title_words=set(tokens(record['title'])+tokens(title)),body_words=set(tokens(record['full_text'])),custom=True,
            locations=[{'node':node,'path':path,'words':set(tokens(path)),'number':0,'view':view}])
    return index

def custom_card(store,node,ident):
    record=store.get(ident)
    if not record or record['node']!=node:raise ValueError('Shablon topilmadi.')
    from display_names import display_title
    return display_title(ident,record['title'])+'\n\nTo‘ldiriladigan maydonlar: '+str(len(record['fields'])),{'inline_keyboard':[
        [{'text':'📝 Hujjatni to‘ldirish','callback_data':'doc:start:'+ident}],
        [{'text':'⬅️ Bo‘lim ro‘yxati','callback_data':'section:'+node},{'text':'🏠 Asosiy menyu','callback_data':'home'}]]}
