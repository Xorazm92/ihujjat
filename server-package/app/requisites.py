"""Extract only explicit customer requisites from pasted text. No network."""
import re
from html import unescape

CUSTOMER_LABELS={'name':'Firma nomi','inn':'STIR','address':'Manzil','director':'Rahbar F.I.Sh.','phone':'Telefon','bank':'Bank nomi','account':'Hisob raqami','mfo':'MFO'}
def fold(text):
    return re.sub(r'\s+',' ',re.sub(r'[‘’ʻʼ`´]',"'",text.casefold())).strip(' :：—–-')
ALIASES={
 'name':("firma nomi","tashkilot nomi","korxona nomi","nomi","buyurtmachi","to'liq nomi","qisqa nomi","официальное название организации","краткое название организации","полное наименование","наименование","наименование организации","название организации"),
 'inn':('stir','inn','инн','стир','stir (inn)','стир (инн)','stir/inn'),
 'address':('manzil','manzili','yuridik manzil','yuridik manzili','адрес','юридический адрес','юридик манзил'),
 'director':('rahbar','rahbari','direktor','rahbar f.i.sh.','rahbarning f.i.sh.','rahbarning fish','direktor f.i.sh.','директор','руководитель','раҳбар','фио руководителя'),
 'phone':('telefon','telefon raqami','tel','тел','телефон','номер телефона','телефон рақами'),
 'bank':('bank','bank nomi','банк','наименование банка','банк номи'),
 'account':('hisob raqam','hisob raqami','hisobraqam','расчетный счет','расчётный счёт','р/с','x/r','h/r','ҳ/р','ҳисоб рақами'),
 'mfo':('mfo','мфо')}
LOOKUP={fold(label):key for key,labels in ALIASES.items() for label in labels}
STOP=re.compile(r"^(?:ro'yxatdan|davlat xizmat|faollik|holati|thsht|dbibt|ifut|oked|ustav|контакт|kontakt ma|boshqaruv|управлен|barqaror|toifa|soliq qo|yirik soliq|ta'sisch|учред|eslatma|примеч|yuqorida|eng so'nggi|email|elektron pochta|электронная|jshshir|пинфл|pinfl|umumiy ma|регистра|статус|состояние|окэд|устав|статист|reyting|сайт|website|ceo\b|muassis|tashkiliy|mulkchilik)",re.I)

def parse_requisites(text):
    if not isinstance(text,str) or not text.strip():raise ValueError('Rekvizitlar matnini joylang.')
    if len(text)>20000:raise ValueError('Matn 20 000 belgidan oshmasin.')
    text=unescape(re.sub(r'\\r\\n|\\n|\\r','\n',text)).replace('\xa0',' ')
    labels=sorted((re.escape(label) for labels in ALIASES.values() for label in labels),key=len,reverse=True)
    text=re.sub(r'(?<!\w)('+ '|'.join(labels)+r')\s*[:：]',r'\n\1:',text,flags=re.I)
    values={};current=None;priority=0;header=[];active=[];header_open=True
    def flush():
        if current and active:values.setdefault(current,[]).append((' '.join(' '.join(active).split()).strip(' |;'),priority))
        active.clear()
    for raw in text.splitlines():
        line=raw.strip(' \t|*');line=re.sub(r'^(?:email|Image:)\s+(?=Manzil|Telefon|Rahbar|STIR)','',line,flags=re.I)
        if not line:continue
        if line.startswith(('http://','https://')):flush();current=None;continue
        parts=re.split(r'[:：]|\s+[—–]\s+',line,maxsplit=1)
        title=fold(parts[0]);key=LOOKUP.get(title)
        if key:
            header_open=False
            flush();current=key;priority=3 if title in {"to'liq nomi","официальное название организации","полное наименование"} else 1 if title in {"qisqa nomi","краткое название организации"} else 2
            if len(parts)>1 and parts[1].strip():active.append(parts[1].strip())
            continue
        if STOP.match(fold(line)) or re.fullmatch(r'[\d\s.,%+-]+',line) and current not in {'inn','phone','account','mfo'}:
            header_open=False
            flush();current=None;continue
        if current:
            if active and current not in {'address','bank'}:flush();current=None
            else:active.append(line);continue
        if header_open and len(header)<5:header.append(line)
    flush()
    if 'name' not in values:
        for line in header:
            if re.search(r'\b(?:MCHJ|МЧЖ|ООО|XK|ХК)\b|mas.uliyati cheklangan',line,re.I):
                values['name']=[(re.sub(r'^Tashkilot haqida\s*[-—]\s*','',line,flags=re.I),1)];break
    result={};warnings=[]
    for key,items in values.items():
        highest=max(rank for value,rank in items);candidates=[]
        for value,rank in items:
            if rank!=highest:continue
            if key in {'inn','account','mfo'}:
                value=re.sub(r'[\s-]','',value);size={'inn':9,'account':20,'mfo':5}[key]
                if not re.fullmatch(r'[0-9]{%d}'%size,value):continue
            elif key=='phone':
                clean=[]
                for number in re.split(r'[,;]|\s*/\s*',value):
                    digits=re.sub(r'[\s()+-]','',number)
                    if re.fullmatch(r'[0-9]{9}',digits):digits='998'+digits
                    if re.fullmatch(r'998[0-9]{9}',digits):clean.append('+'+digits)
                if not clean:continue
                value=clean[0]
                if len(clean)>1:warnings.append('Bir nechta telefon topildi. Birinchisi qo‘yildi; tekshiring.')
            if not value or len(value)>500:continue
            if value not in candidates:candidates.append(value)
        if len(candidates)==1:result[key]=candidates[0]
        elif len(candidates)>1:warnings.append(CUSTOMER_LABELS[key]+' uchun turli qiymatlar topildi. Qo‘lda tekshiring.')
    return result,warnings
