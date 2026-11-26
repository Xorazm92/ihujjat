"""Offline Uzbek document search; no user query is sent to external services."""
import json
import re
import secrets
import time
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path
from display_names import PAGE_SIZE, display_title

ROOT = Path(__file__).parent
CYRILLIC = dict(zip('абвгдеёзийклмнопрстуфхцъыьэқғҳў',
                   ['a','b','v','g','d','e','yo','z','i','y','k','l','m','n','o','p','r','s','t','u','f','x','ts','','i','','e','q','g','h','o']))
CYRILLIC.update({'ж':'j','ч':'ch','ш':'sh','щ':'shch','ю':'yu','я':'ya'})
ALIASES = {'avto':'avtotransport','avtomobil':'avtotransport','mashina':'avtotransport',
           'dogovor':'shartnoma','kontrakt':'shartnoma','contract':'shartnoma',
           'contractlar':'shartnoma','zayavlenie':'ariza'}
STOP = {'va','oid','boyicha','togrisida','haqida','uchun','bilan','qilish'}

def normalize(value):
    value = unicodedata.normalize('NFKC', value).casefold()
    value = ''.join(CYRILLIC.get(c, c) for c in value)
    value = re.sub(r"['’‘ʻʼ`´ʹ]", '', value)
    return ' '.join(re.findall(r'[a-z0-9]+', value))

def tokens(value):
    return [ALIASES.get(w, w) for w in normalize(value).split()]

def match_word(query, words, fuzzy=False):
    if query in words:
        return 1.0
    if len(query) >= 3 and any(w.startswith(query) for w in words):
        return 0.9
    if fuzzy and len(query) >= 5:
        candidates = [w for w in words if abs(len(w)-len(query)) <= 2]
        best = max((SequenceMatcher(None, query, w).ratio() for w in candidates), default=0)
        return best * 0.7 if best >= 0.82 else 0
    return 0

class SearchIndex:
    def __init__(self, nodes, collections):
        self.documents = {}
        for node, documents, view in collections:
            path = []
            current = node
            while current is not None:
                path.append(nodes[current]['title']); current = nodes[current]['parent']
            path = ' → '.join(reversed(path))
            for number, document in enumerate(documents):
                ident = document['id']
                entry = self.documents.get(ident)
                if entry is None:
                    source = ROOT/'templates'/f'legal_{ident}.json'
                    body = json.loads(source.read_text(encoding='utf8'))['full_text'] if source.exists() else ''
                    body = re.sub(r'\.html-preview\{[^}]*\}', ' ', body)
                    entry = dict(document, title=display_title(ident,document['title']), title_words=set(tokens(document['title'])+tokens(document.get('original_title',''))+tokens(display_title(ident,document['title']))),
                                 body_words=set(tokens(body)), locations=[])
                    self.documents[ident] = entry
                entry['locations'].append({'node':node,'path':path,'words':set(tokens(path)),
                                           'view':view,'number':number})

    def find(self, query):
        normalized = normalize(query)
        words = list(dict.fromkeys(w for w in tokens(query) if w not in STOP))
        if not words:
            return []
        if len(words)==1 and words[0].isdigit():
            document = self.documents.get(words[0])
            return [(document, document['locations'][0], 'ID bo‘yicha')] if document else []
        def collect(fuzzy=False, body=False):
            results=[]
            for document in self.documents.values():
                candidates=[]
                for location in document['locations']:
                    scores=[]
                    for word in words:
                        title = match_word(word, document['title_words'], fuzzy)
                        category = match_word(word, location['words'], False)
                        content = match_word(word, document['body_words'], False) if body else 0
                        scores.append(max(title*10, category*2, content))
                    if all(scores):
                        score=sum(scores)
                        if normalized==normalize(document['title']):score+=100
                        elif normalized in normalize(document['title']):score+=20
                        candidates.append((score,location))
                if candidates:
                    score,location=max(candidates,key=lambda x:x[0])
                    results.append((score,document,location))
            results.sort(key=lambda x:(-x[0],normalize(x[1]['title']),int(x[1]['id'])))
            label='Matndan topildi' if body else 'Yaqin moslik' if fuzzy else ''
            return [(document,location,label) for _,document,location in results]
        results=collect()
        if not results:results=collect(fuzzy=True)
        if not results and len(words)>=2:results=collect(body=True)
        return results

class SearchFlow:
    def __init__(self, bot, index):
        self.bot, self.index = bot, index
        self.sessions = {}

    def prompt(self):
        return ('🔎 Hujjat qidirish\n\nHujjat nomi, mavzusi yoki raqamini yozing.\n'
                'Masalan: ijara, mehnat shartnomasi, алимент, 2703.\n'
                'Lotin va kirill yozuvida qidirishingiz mumkin.',
                {'inline_keyboard':[[{'text':'🏠 Asosiy menyu','callback_data':'home'}]]})

    def results_view(self, session, page):
        results=session['results'];count=max(1,(len(results)+PAGE_SIZE-1)//PAGE_SIZE)
        if not 0<=page<count:raise ValueError('Noto‘g‘ri qidiruv sahifasi')
        key=session['key'];text=f"🔎 {session['query']}\n\n"
        rows=[]
        for number,(document,location,label) in enumerate(results[page*PAGE_SIZE:page*PAGE_SIZE+PAGE_SIZE],page*PAGE_SIZE+1):
            title=document['title'][:350];path=location['path'][:250]
            status=' · Manba ochilmayapti' if document.get('unavailable') else ''
            text+=f"{number}. {title}\n{path}{status}"+(f'\n{label}' if label else '')+'\n\n'
            rows.append([{'text':f'{number}. Hujjatni ochish','callback_data':f'srch:{key}:doc:{number-1}'}])
        if results:
            text+=f'Jami {len(results)} ta natija · Sahifa {page+1}/{count}.'
            nav=[]
            if page:nav.append({'text':'◀️ Oldingi','callback_data':f'srch:{key}:page:{page-1}'})
            if page+1<count:nav.append({'text':'Keyingi ▶️','callback_data':f'srch:{key}:page:{page+1}'})
            if nav:rows.append(nav)
        else:text+='Hujjat topilmadi. Qisqaroq nom yoki boshqa kalit so‘z bilan qayta yozing.'
        rows.extend([[{'text':'🔎 Yangi qidiruv','callback_data':'search'}],
                     [{'text':'🏠 Asosiy menyu','callback_data':'home'}]])
        return text,{'inline_keyboard':rows}

    def handle(self, update):
        now=time.time()
        for ident in list(self.sessions):
            if self.sessions[ident]['expires']<=now:del self.sessions[ident]
        callback=update.get('callback_query');message=callback.get('message',{}) if callback else update.get('message',{})
        chat=message.get('chat',{});chat_id=chat.get('id');data=callback.get('data','') if callback else ''
        value=message.get('text','').strip() if not callback else ''
        command=value.split()[0].split('@')[0] if value else ''
        if data in {'home','documents'} or data.startswith(('section:','doc:start:','lease:start')) or command in {'/start','/menu','/cancel'}:
            existed=self.sessions.pop(chat_id,None)
            if command=='/cancel' and existed:
                self.bot.api('sendMessage',chat_id=chat_id,text='Qidiruv bekor qilindi. Menyu uchun /start bosing.');return True
            return False
        if data=='search' or command=='/search':
            if chat.get('type')!='private':
                self.bot.api('sendMessage',chat_id=chat_id,text='Qidirish uchun botning shaxsiy chatiga o‘ting.');return True
            active=chat_id in self.bot.lease.sessions or chat_id in self.bot.legal.active
            if active:
                self.bot.api('sendMessage',chat_id=chat_id,text='Avval hujjatni to‘ldirishni yakunlang yoki /cancel bilan bekor qiling.');return True
            self.sessions[chat_id]={'key':secrets.token_hex(4),'expires':now+3600,'results':[],'query':''}
            text,keyboard=self.prompt()
        elif data.startswith('srch:'):
            parts=data.split(':');session=self.sessions.get(chat_id)
            if len(parts)!=4 or not session or parts[1]!=session['key'] or not parts[3].isdigit():
                self.bot.api('sendMessage',chat_id=chat_id,text='Qidiruv tugmasi eskirgan. 🔎 Hujjat qidirish tugmasini qayta bosing.');return True
            number=int(parts[3])
            try:
                if parts[2]=='page':text,keyboard=self.results_view(session,number)
                elif parts[2]=='doc' and number<len(session['results']):
                    document,location,_=session['results'][number]
                    text,keyboard=location['view'](document['id'],location['number'])
                    keyboard['inline_keyboard'].insert(0,[{'text':'⬅️ Qidiruv natijalari','callback_data':f"srch:{session['key']}:page:{number//PAGE_SIZE}"}])
                else:raise ValueError('Noto‘g‘ri tugma')
            except ValueError:return True
        elif not callback and chat_id in self.sessions and value:
            if value.startswith('/'):
                self.bot.api('sendMessage',chat_id=chat_id,text='Qidiruv uchun hujjat nomini yozing. Bekor qilish: /cancel');return True
            words=tokens(value)
            if len(value)>120 or len(normalize(value))<2 or len(words)>8 or any(ord(c)<32 for c in value):
                self.bot.api('sendMessage',chat_id=chat_id,text='2–120 belgidan iborat, ko‘pi bilan 8 so‘zli so‘rovni bitta qatorda yozing.');return True
            session=self.sessions[chat_id]
            session.update(query=value,results=self.index.find(value),key=secrets.token_hex(4),expires=now+3600)
            text,keyboard=self.results_view(session,0)
        else:return False
        edit=bool(callback) and not update.get('_command')
        method='editMessageText' if edit else 'sendMessage'
        if callback and message.get('text')==text:return True
        payload={'chat_id':chat_id,'text':text,'reply_markup':keyboard}
        if edit:payload['message_id']=message['message_id']
        self.bot.api(method,**payload)
        return True
