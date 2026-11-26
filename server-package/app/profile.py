"""My companies, private chat only, with explicit save/delete."""
import secrets
import time
from companies import FIELDS,validate

class ProfileFlow:
    def __init__(self,bot,store):self.bot,self.store,self.sessions=bot,store,{}
    def send(self,chat,text,rows=None):
        self.bot.api('sendMessage',chat_id=chat,text=text,reply_markup={'inline_keyboard':rows or [[{'text':'🏠 Asosiy menyu','callback_data':'home'}]]})
    def action(self,s,action):return 'prof:'+s['nonce']+':'+action
    def listing(self,chat,page=0):
        firms=self.store.list(chat);count=max(1,(len(firms)+4)//5)
        if not 0<=page<count:return
        s={'mode':'list','nonce':secrets.token_hex(4),'expires':time.time()+3600};self.sessions[chat]=s
        buttons=[{'text':f['name'][:40],'callback_data':self.action(s,'open'+f['id'])} for f in firms[page*5:page*5+5]]
        rows=[buttons[i:i+2] for i in range(0,len(buttons),2)]
        nav=[]
        if page:nav.append({'text':'◀️ Oldingi','callback_data':self.action(s,'page'+str(page-1))})
        if page+1<count:nav.append({'text':'Keyingi ▶️','callback_data':self.action(s,'page'+str(page+1))})
        if nav:rows.append(nav)
        rows.extend([[{'text':'➕ Firma qo‘shish','callback_data':self.action(s,'new')}],[{'text':'🏠 Asosiy menyu','callback_data':'home'}]])
        self.send(chat,f'🏢 Firmalarim\n\nJami {len(firms)} ta firma.\n'+('Firmani tanlang.' if firms else 'Hozircha firma qo‘shilmagan.'),rows)
    def card(self,chat,ident):
        firm=self.store.get(chat,ident)
        if not firm:self.send(chat,'Firma topilmadi.');return
        s={'mode':'card','id':ident,'nonce':secrets.token_hex(4),'expires':time.time()+3600};self.sessions[chat]=s
        text='🏢 '+firm['name']+'\n\n'+'\n'.join(f'{i+1}. {label}: {firm[key] or "Bo‘sh"}' for i,(key,label,_) in enumerate(FIELDS))
        self.send(chat,text[:3900],[[{'text':'✏️ Tahrirlash','callback_data':self.action(s,'edit')},{'text':'🗑 O‘chirish','callback_data':self.action(s,'delete')}],[{'text':'⬅️ Firmalarim','callback_data':'companies'}]])
    def question(self,chat,s):
        s['nonce']=secrets.token_hex(4);key,label,optional=FIELDS[s['index']]
        rows=[[{'text':'Bo‘sh qoldirish','callback_data':self.action(s,'skip')}]] if optional else []
        rows.append([{'text':'Bekor qilish','callback_data':self.action(s,'cancel')}])
        self.send(chat,f'Firma rekvizitlari {s["index"]+1}/{len(FIELDS)}\n\n{label}\n\n'+('Bilinmasa “Bo‘sh qoldirish”ni bosing.\n' if optional else '')+'Bekor qilish: /cancel',rows)
    def review(self,chat,s):
        s.update(mode='review',nonce=secrets.token_hex(4))
        chunk='Firma ma’lumotlarini tekshiring:\n\n'
        for i,(key,label,_) in enumerate(FIELDS):
            line=f'{i+1}. {label}: {s["answers"].get(key) or "Bo‘sh"}\n\n'
            if len(chunk)+len(line)>3500:self.send(chat,chunk);chunk=''
            chunk+=line
        self.send(chat,chunk,[[{'text':'✅ Saqlash','callback_data':self.action(s,'save')}],[{'text':'✏️ Tuzatish','callback_data':self.action(s,'fix')}],[{'text':'Bekor qilish','callback_data':self.action(s,'cancel')}]])
    def accept(self,chat,s,value):
        key,_,_=FIELDS[s['index']]
        try:s['answers'][key]=validate(key,value)
        except ValueError as error:self.send(chat,str(error));return
        if s.pop('editing',False) or s['index']==len(FIELDS)-1:self.review(chat,s)
        else:s['index']+=1;self.question(chat,s)
    def handle(self,update):
        for chat in list(self.sessions):
            if self.sessions[chat]['expires']<time.time():del self.sessions[chat]
        cb=update.get('callback_query');msg=cb.get('message',{}) if cb else update.get('message',{})
        chat=msg.get('chat',{});owner=chat.get('id');data=cb.get('data','') if cb else '';value=msg.get('text','').strip() if not cb else ''
        command=value.split()[0].split('@')[0] if value else ''
        if data in {'home','documents'} or data.startswith(('section:','doc:start:','lease:start')) or command in {'/start','/menu','/cancel'}:
            existed=self.sessions.pop(owner,None)
            if command=='/cancel' and existed:self.send(owner,'Firma tahriri bekor qilindi. Saqlangan rekvizitlar o‘zgarmadi.');return True
            return False
        relevant=data=='companies' or data.startswith('prof:') or owner in self.sessions
        if not relevant:return False
        if chat.get('type')!='private':self.send(owner,'Profil uchun botning shaxsiy chatiga o‘ting.');return True
        if data=='companies':
            if owner in self.bot.lease.sessions or owner in self.bot.legal.active:
                self.send(owner,'Avval hujjatni yakunlang yoki /cancel bilan bekor qiling.');return True
            self.bot.search.sessions.pop(owner,None)
            self.listing(owner);return True
        s=self.sessions.get(owner)
        if cb and data.startswith('prof:'):
            parts=data.split(':')
            if not s or len(parts)!=3 or parts[1]!=s['nonce']:self.send(owner,'Profil tugmasi eskirgan. Profilni qayta oching.');return True
            action=parts[2]
            if action=='cancel':self.listing(owner)
            elif action.startswith('page') and action[4:].isdigit() and s['mode']=='list':self.listing(owner,int(action[4:]))
            elif action.startswith('open') and s['mode']=='list':self.card(owner,action[4:])
            elif action=='new' and s['mode']=='list':
                s.update(mode='question',answers={},index=0);self.question(owner,s)
            elif action=='edit' and s['mode']=='card':
                firm=self.store.get(owner,s['id'])
                if firm:s.update(answers={key:firm[key] for key,_,_ in FIELDS});self.review(owner,s)
            elif action=='fix' and s['mode']=='review':
                s.update(mode='edit_number',nonce=secrets.token_hex(4));self.send(owner,f'Tuzatmoqchi bo‘lgan maydon raqamini yozing (1–{len(FIELDS)}).')
            elif action=='skip' and s['mode']=='question' and FIELDS[s['index']][2]:self.accept(owner,s,'-')
            elif action=='save' and s['mode']=='review':
                ident=self.store.save(owner,s['answers'],s.get('id'));self.send(owner,'Firma saqlandi.');self.card(owner,ident)
            elif action=='delete' and s['mode']=='card':
                s.update(mode='delete',nonce=secrets.token_hex(4));self.send(owner,'Shu firmani o‘chirishni tasdiqlaysizmi?',[[{'text':'Ha, o‘chirish','callback_data':self.action(s,'confirmdelete')}],[{'text':'Bekor qilish','callback_data':self.action(s,'cancel')}]])
            elif action=='confirmdelete' and s['mode']=='delete':self.store.delete(owner,s['id']);self.listing(owner)
            return True
        if s and s['mode'] in {'question','edit_number','review'}:
            if cb:self.send(owner,'Firma tahririni yakunlang yoki /cancel bosing.')
            elif value.startswith('/'):self.send(owner,'Firma tahririni yakunlang yoki /cancel bilan bekor qiling.')
            elif s['mode']=='question':self.accept(owner,s,value)
            elif s['mode']=='edit_number':
                if value.isascii() and value.isdigit() and 1<=int(value)<=len(FIELDS):s.update(mode='question',index=int(value)-1,editing=True);self.question(owner,s)
                else:self.send(owner,f'1–{len(FIELDS)} oralig‘idagi raqamni yozing.')
            else:self.send(owner,'Saqlash yoki Tuzatish tugmasini bosing.')
            return True
        return False
