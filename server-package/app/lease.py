from display_names import display_title
"""2703-shartnoma: tekshiriladigan savol-javob va lokal DOCX generatori."""
import io
import json
import re
import secrets
import time
from datetime import datetime
from decimal import Decimal, InvalidOperation
from companies import mappings, autofill
from billing import InsufficientFunds
from pathlib import Path

TEMPLATE = json.loads((Path(__file__).parent / "templates" / "lease.json").read_text(encoding="utf-8"))
ALIASES = {"13": "7", "22": "16"}
FIELDS = [f for f in TEMPLATE["fields"] if f["id"] not in ALIASES]
OPTIONAL = {"31", "32", "33", "34"}
NUMERIC = {"9": 20, "18": 20, "10": 9, "19": 9, "11": 5, "20": 5, "12": 5, "21": 5}
LABELS = [
    "Shartnoma sanasi (KK.OO.YYYY)", "Shartnoma raqami", "Shartnoma tuziladigan shahar yoki tuman",
    "Ijaraga beruvchi uy-joy mulkdorlari shirkatining nomi", "Shirkat raisining F.I.Sh.",
    "Ijaraga beruvchining yuridik manzili", "Ijaraga beruvchining hisob raqami",
    "Ijaraga beruvchining STIR raqami", "Ijaraga beruvchining MFO raqami", "Ijaraga beruvchining OKED raqami",
    "Ijaraga oluvchi tashkilot nomi va huquqiy shakli", "Ijaraga oluvchi rahbarining F.I.Sh.",
    "Ijaraga oluvchining yuridik manzili", "Ijaraga oluvchining hisob raqami", "Ijaraga oluvchining STIR raqami",
    "Ijaraga oluvchining MFO raqami", "Ijaraga oluvchining OKED raqami", "Yerto‘la joylashgan manzil",
    "Yerto‘laning maydoni (kv.m, faqat son)", "Ijara muddati (boshlanish va tugash sanalarini aniq yozing)",
    "Yerto‘ladan foydalanish maqsadi", "Bir oylik ijara haqi (so‘m, faqat son)",
    "Har oy to‘lovning oxirgi kuni (1–31)", "Kommunal va boshqa xarajatlar ijara haqiga kiradimi?",
    "Ijaraga beruvchining qo‘shimcha huquqlari", "Ijaraga beruvchining qo‘shimcha majburiyatlari",
    "Ijaraga oluvchining qo‘shimcha huquqlari", "Ijaraga oluvchining qo‘shimcha majburiyatlari",
]
for field, label in zip(FIELDS, LABELS):
    field["prompt"] = label


def validate(field_id, value):
    value = value.strip()
    if not value or len(value) > 500 or any(ord(c) < 32 for c in value):
        raise ValueError("1–500 belgidan iborat javob kiriting, bitta qatorda yozing.")
    if field_id in OPTIONAL and value == "-":
        return ""
    if field_id in NUMERIC:
        value = value.replace(" ", "")
        if not re.fullmatch(r"[0-9]{%d}" % NUMERIC[field_id], value):
            raise ValueError(f"{NUMERIC[field_id]} ta raqam kiriting.")
    if field_id == "2":
        if not re.fullmatch(r"[0-9]{2}\.[0-9]{2}\.[0-9]{4}", value):
            raise ValueError("Sanani KK.OO.YYYY shaklida yozing.")
        try:
            datetime.strptime(value, "%d.%m.%Y")
        except ValueError:
            raise ValueError("Bunday sana mavjud emas.") from None
    if field_id in {"25", "28"}:
        value = value.replace(" ", "").replace(",", ".")
        if not re.fullmatch(r"[0-9]{1,15}(\.[0-9]{1,2})?", value):
            raise ValueError("Musbat son kiriting; kasr uchun nuqta yoki vergul ishlating.")
        try:
            if Decimal(value) <= 0:
                raise ValueError("Qiymat noldan katta bo‘lishi kerak.")
        except InvalidOperation:
            raise ValueError("Son kiriting.") from None
        value = value.replace(".", ",")
    if field_id == "29" and not (re.fullmatch(r"[0-9]{1,2}", value) and 1 <= int(value) <= 31):
        raise ValueError("1 dan 31 gacha kun kiriting.")
    if field_id == "30":
        options = {"kiradi": "киради", "kirmaydi": "кирмайди", "киради": "киради", "кирмайди": "кирмайди"}
        if value.lower() not in options:
            raise ValueError("“Kiradi” yoki “Kirmaydi” deb yozing.")
        value = options[value.lower()]
    return value


def full_answers(answers):
    output = {f["id"]: validate(f["id"], answers.get(f["id"], "") or ("-" if f["id"] in OPTIONAL else "")) for f in FIELDS}
    for target, origin in ALIASES.items():
        output[target] = output[origin]
    return output


def make_docx(answers):
    from word_format import clean_styles
    from docx import Document
    from docx.shared import Cm, Pt, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    values = full_answers(answers)
    def fill(text):
        return re.sub(r"\{\{(\d+)\}\}", lambda m: values[m[1]], text)
    document = Document()
    section = document.sections[0]
    section.page_width, section.page_height = Cm(21), Cm(29.7)
    section.top_margin = section.bottom_margin = Cm(2)
    section.left_margin, section.right_margin = Cm(2.5), Cm(2)
    normal = document.styles["Normal"]
    normal.font.name, normal.font.size = "Times New Roman", Pt(12)
    normal.font.color.rgb = RGBColor(0, 0, 0)
    normal.paragraph_format.space_after = Pt(4)
    normal.paragraph_format.line_spacing = 1.05
    for style_name in ("Title", "Heading 1", "Heading 2"):
        document.styles[style_name].font.name = "Times New Roman"
        document.styles[style_name].font.color.rgb = RGBColor(0, 0, 0)
    clean_styles(document)
    document.core_properties.author = ""
    document.core_properties.title = "Нотурар жойни ижарага бериш тўғрисида шартнома"
    for index, block in enumerate(TEMPLATE["blocks"]):
        if block["type"] == "paragraph":
            text = fill(block["text"])
            if not text.strip():
                continue
            paragraph = document.add_paragraph(text)
            if index == 0:
                paragraph.style = document.styles["Title"]
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER if block["center"] else WD_ALIGN_PARAGRAPH.JUSTIFY
            paragraph.paragraph_format.widow_control = True
            if block["bold"]:
                paragraph.paragraph_format.keep_with_next = True
                paragraph.paragraph_format.space_before = Pt(8)
            for run in paragraph.runs:
                run.bold = block["bold"]
                run.font.name, run.font.size = "Times New Roman", Pt(12)
                run.font.color.rgb = RGBColor(0, 0, 0)
        else:
            rows = block["rows"]
            table = document.add_table(rows=len(rows), cols=max(map(len, rows)))
            table.autofit = False
            for column in table.columns:
                column.width = Cm(16.5 / len(table.columns))
            for row, cells in zip(table.rows, rows):
                prop = OxmlElement("w:cantSplit")
                row._tr.get_or_add_trPr().append(prop)
                for cell, text in zip(row.cells, cells):
                    # Source uses borderless layout for date/number and requisites.
                    cell.text = fill(text)
                    for paragraph in cell.paragraphs:
                        paragraph.paragraph_format.space_after = Pt(4)
                        for run in paragraph.runs:
                            run.font.name, run.font.size = "Times New Roman", Pt(11)
                    borders = OxmlElement("w:tcBorders")
                    for edge in ("top", "left", "bottom", "right"):
                        element = OxmlElement("w:" + edge)
                        element.set(qn("w:val"), "nil")
                        borders.append(element)
                    cell._tc.get_or_add_tcPr().append(borders)
    from word_format import align_seals
    align_seals(document)
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


class LeaseFlow:
    def __init__(self, bot, spec=None):
        self.bot = bot
        self.spec=spec
        self.fields = spec.fields if spec else FIELDS
        self.validator = spec.validate if spec else validate
        self.generator = spec.make_docx if spec else make_docx
        self.optional = spec.optional if spec else OPTIONAL
        self.prefix = "doc:" if spec else "lease:"
        self.start_data = "doc:start:" + spec.id if spec else "lease:start"
        self.filename = spec.data.get('output_prefix', 'Shartnoma') + "_" + spec.id + ".docx" if spec else "Yertola_ijara_shartnomasi.docx"
        self.intro = (display_title(spec.id,spec.title) + "\n\nHujjatning qo‘llanish shartlarini tekshirib to‘ldiring.") if spec else "Bu namuna shirkat tomonidan ko‘p qavatli uy yerto‘lasini ijaraga berish uchun. Matn kirill yozuvida; javoblarni ham kirillda yozishingiz mumkin."
        self.is_lease = spec is None
        self.title=display_title(spec.id,spec.title) if spec else 'Noturar joyni ijaraga berish shartnomasi'
        self.template_id=spec.id if spec else '2703'
        self.sessions = {}

    def send(self, chat_id, text, keyboard=None):
        self.bot.api("sendMessage", chat_id=chat_id, text=text,
                     **({"reply_markup": {"inline_keyboard": keyboard}} if keyboard else {}))

    def action(self, session, action):
        return self.prefix + session["nonce"] + ":" + action

    def company_choice(self, chat_id, session, page=0):
        firms=self.bot.companies.list(chat_id)
        count=max(1,(len(firms)+4)//5)
        if not 0<=page<count:return
        session.update(mode='company',nonce=secrets.token_hex(4))
        rows=[[{'text':f['name'][:60],'callback_data':self.action(session,'firm'+f['id'])}] for f in firms[page*5:page*5+5]]
        nav=[]
        if page:nav.append({'text':'◀️ Oldingi','callback_data':self.action(session,'firmpage'+str(page-1))})
        if page+1<count:nav.append({'text':'Keyingi ▶️','callback_data':self.action(session,'firmpage'+str(page+1))})
        if nav:rows.append(nav)
        rows.extend([[{'text':'Firmani tanlamasdan davom etish','callback_data':self.action(session,'manual')}],[{'text':'Bekor qilish','callback_data':self.action(session,'cancel')}]])
        self.send(chat_id,'🏢 Hujjat uchun o‘z firmangizni tanlang.\n\nFirma rekvizitlari faqat siz tanlagan tarafga kiritiladi.',rows)

    def issuer_choice(self,chat_id,session):
        session.update(mode='issuer',nonce=secrets.token_hex(4))
        buttons=[{'text':c['name'],'callback_data':self.action(session,'issuer'+c['id'])} for c in self.spec.issuer_options()]
        self.send(chat_id,'🏢 Ijrochi firmangizni tanlang. Rekvizitlari avtomatik kiritiladi.',[buttons[i:i+2] for i in range(0,len(buttons),2)]+[[{'text':'Bekor qilish','callback_data':self.action(session,'cancel')}]])

    def begin_questions(self, chat_id, session):
        remaining=[i for i,f in enumerate(self.fields) if f['id'] not in session['answers']]
        if not remaining:self.review(chat_id,session);return
        session.update(mode='question',index=remaining[0]);self.question(chat_id,session)

    def apply_company(self, chat_id, session, role):
        answers=autofill(self.fields,session['company'],role,self.validator)
        session['answers'].update(answers);session['autofilled']=set(answers)
        session['company_role']=role
        self.send(chat_id,f"{session['company']['name']}\n{mappings(self.fields)[role]['title']} sifatida {len(answers)} ta maydon avtomatik kiritildi.\nUlar qayta so‘ralmaydi; yakuniy tekshiruvda tuzatishingiz mumkin.")
        self.begin_questions(chat_id,session)

    def question(self, chat_id, session):
        session["nonce"] = secrets.token_hex(4)
        index = session["index"]
        field = self.fields[index]
        text = f"Savol {index + 1}/{len(self.fields)}\n\n{field['prompt']}"
        if field.get("hint"):
            text += "\n\n" + field["hint"]
        if field["id"] in self.optional:
            text += "\nMa’lumot ixtiyoriy. Kiritmasangiz, “Bo‘sh qoldirish”ni bosing."
        if self.is_lease and field["id"] == "26":
            text += "\nMasalan: 01.11.2026 dan 31.10.2027 gacha"
        if self.is_lease and field["id"] == "29":
            text += "\n29–31-kun hamma oyda bo‘lmaydi; bunday kun tanlansa qisqa oylar uchun tartibni kelishish kerak."
        text += "\n\nBekor qilish: /cancel"
        keyboard = []
        if field.get("choices"):
            keyboard.extend([[{"text": choice, "callback_data": self.action(session, "pick" + str(i))}]
                             for i, choice in enumerate(field["choices"])])
        if field["id"] in self.optional:
            keyboard.append([{"text": "Bo‘sh qoldirish", "callback_data": self.action(session, "skip")}])
        if self.is_lease and field["id"] == "30":
            keyboard.append([{"text": word, "callback_data": self.action(session, word)} for word in ("Kiradi", "Kirmaydi")])
        if any(self.fields[i]['id'] not in session.get('autofilled',set()) for i in range(index)) and not session.get("editing"):
            keyboard.append([{"text": "⬅️ Oldingi savol", "callback_data": self.action(session, "back")}])
        self.send(chat_id, text, keyboard)

    def review(self, chat_id, session):
        session["mode"] = "review"
        session["nonce"] = secrets.token_hex(4)
        chunk = "Ma’lumotlarni tekshiring:\n\n"
        if hasattr(self.spec,'issuer_options') and self.spec.issuer:
            chosen=next(c for c in self.spec.issuer_options() if c['id']==self.spec.issuer)
            chunk+='Ijrochi: '+chosen['name']+'\n\n'
        for index, field in enumerate(self.fields):
            origin=' [Firmadan]' if field['id'] in session.get('autofilled',set()) else ''
            if field['id'] in session.get('edited_prefill',set()):origin=' [Firmadan, tahrirlangan]'
            line = f"{index + 1}. {field['prompt']}{origin}:\n{session['answers'][field['id']] or 'Bo‘sh'}\n\n"
            if len(chunk) + len(line) > 3500:
                self.send(chat_id, chunk)
                chunk = ""
            chunk += line
        self.send(chat_id, chunk)
        if hasattr(self.spec,'validate_complete'):
            try:self.spec.validate_complete(session['answers'])
            except ValueError as error:
                self.send(chat_id,str(error),[[{'text':'✏️ Tuzatish','callback_data':self.action(session,'edit')}],[{'text':'Bekor qilish','callback_data':self.action(session,'cancel')}]])
                return
        balance=self.bot.billing.summary(chat_id)
        price='Bepul imkoniyatdan foydalaniladi.' if balance['free_left']>balance['held_free'] else 'Word muvaffaqiyatli yuborilganda 1 000 Ucoin yechiladi.'
        if getattr(self.spec,'special',False):price='Maxsus bo‘lim: bepul. Ucoin va bepul limit sarflanmaydi.'
        self.send(chat_id, "Tuzatish uchun “Tuzatish”ni bosing. Tasdiqlasangiz Word hujjat tayyorlanadi.\n\n"+price, [
            [{"text": "✏️ Tuzatish", "callback_data": self.action(session, "edit")}],
            [{"text": "✅ Tasdiqlash va Word olish", "callback_data": self.action(session, "generate")}],
            *([[{'text':'🏢 Ijrochini almashtirish','callback_data':self.action(session,'issuer_change')}]] if hasattr(self.spec,'issuer_options') else []),
            [{"text": "Bekor qilish", "callback_data": self.action(session, "cancel")}],
        ])

    def accept(self, chat_id, session, value):
        field = self.fields[session["index"]]
        try:
            clean = self.validator(field["id"], value)
        except ValueError as error:
            self.send(chat_id, str(error))
            return
        session["answers"][field["id"]] = clean
        if session.get('editing') and field['id'] in session.get('autofilled',set()):session.setdefault('edited_prefill',set()).add(field['id'])
        if session.pop("editing", False):
            self.review(chat_id, session)
        else:
            remaining=[i for i in range(session['index']+1,len(self.fields)) if self.fields[i]['id'] not in session.get('autofilled',set())]
            if not remaining:self.review(chat_id,session)
            else:session['index']=remaining[0];self.question(chat_id,session)

    def handle(self, update):
        for expired_id in list(self.sessions):
            if time.time() > self.sessions[expired_id]["expires"]:
                del self.sessions[expired_id]
        callback = update.get("callback_query")
        message = callback.get("message", {}) if callback else update.get("message", {})
        chat = message.get("chat", {})
        chat_id = chat.get("id")
        if getattr(self.spec,'special',False) and not self.bot.special.allowed(chat_id):
            self.sessions.pop(chat_id,None);self.send(chat_id,'Maxsus bo‘lim ruxsati olib tashlangan.');return True
        # Requisites are collected only in a private bot chat.
        data = callback.get("data", "") if callback else ""
        value = message.get("text", "").strip() if not callback else ""
        command = value.split()[0].split("@")[0] if value else ""
        if command in {"/start", "/menu", "/cancel"} or data == "home":
            had_session = self.sessions.pop(chat_id, None)
            if command == "/cancel" and had_session:
                self.send(chat_id, "To‘ldirish bekor qilindi. /start orqali menyuga qayting.")
                return True
            return False
        if data == self.start_data:
            if chat.get("type") != "private":
                self.send(chat_id, "Shartnomani to‘ldirish uchun botning shaxsiy chatiga o‘ting.")
                return True
            if chat_id in self.sessions:
                self.send(chat_id, "To‘ldirish allaqachon boshlangan. Bekor qilish: /cancel")
                return True
            session = {"answers": {}, "index": 0, "mode": "question", "expires": time.time() + 3600,'request_key':secrets.token_hex(16)}
            if getattr(self.spec,'special',False):session['request_key']='special:'+session['request_key']
            self.sessions[chat_id] = session
            self.send(chat_id, self.intro + "\n\nJavoblar vaqtincha saqlanadi; bot qayta ishga tushsa yoki 1 soat o‘tsa, qayta boshlash kerak.")
            if hasattr(self.spec,'issuer_options'):self.issuer_choice(chat_id,session)
            elif not getattr(self.spec,'special',False) and self.bot.companies.list(chat_id) and mappings(self.fields):self.company_choice(chat_id,session)
            else:self.begin_questions(chat_id,session)
            return True
        session = self.sessions.get(chat_id)
        if session and time.time() > session["expires"]:
            self.sessions.pop(chat_id, None)
            self.send(chat_id, "To‘ldirish vaqti tugadi. Shartnomani qayta tanlang.")
            return True
        if callback and data.startswith(self.prefix):
            if not session:
                self.send(chat_id, "Bu tugma eskirgan. Shartnomani qayta tanlang.")
                return True
            parts = data.split(":")
            if len(parts) != 3 or parts[1] != session["nonce"]:
                self.send(chat_id, "Eng oxirgi xabardagi tugmani ishlating.")
                return True
            action = parts[2]
            if action == "cancel":
                self.sessions.pop(chat_id, None)
                self.send(chat_id, "To‘ldirish bekor qilindi. /start orqali menyuga qayting.")
            elif action=='issuer_change' and hasattr(self.spec,'issuer_options'):
                self.issuer_choice(chat_id,session)
            elif session['mode']=='issuer':
                if action.startswith('issuer'):
                    try:self.spec=self.spec.for_issuer(action[6:])
                    except ValueError:self.send(chat_id,'Ijrochi firmani ro‘yxatdan tanlang.');return True
                    self.template_id=self.spec.id;self.generator=self.spec.make_docx
                    session['issuer_id']=self.spec.issuer
                    chosen=next(c for c in self.spec.issuer_options() if c['id']==self.spec.issuer)
                    self.send(chat_id,chosen['name']+'\nIjrochi rekvizitlari avtomatik kiritiladi. Endi buyurtmachi ma’lumotlarini kiriting.')
                    self.begin_questions(chat_id,session)
            elif session['mode']=='company':
                if action=='manual':self.begin_questions(chat_id,session)
                elif action.startswith('firmpage') and action[8:].isdigit():self.company_choice(chat_id,session,int(action[8:]))
                elif action.startswith('firm'):
                    firm=self.bot.companies.get(chat_id,action[4:])
                    if firm:
                        session.update(company=firm,mode='company_role',nonce=secrets.token_hex(4))
                        roles=list(mappings(self.fields));session['roles']=roles
                        self.send(chat_id,'Bizning firma hujjatda qaysi taraf?\n\n'+firm['name'],[[{'text':mappings(self.fields)[role]['title'],'callback_data':self.action(session,'role'+str(i))}] for i,role in enumerate(roles)]+[[{'text':'⬅️ Firmani qayta tanlash','callback_data':self.action(session,'choosefirm')}],[{'text':'Bekor qilish','callback_data':self.action(session,'cancel')}]])
                    else:self.send(chat_id,'Firma topilmadi. Qayta tanlang.')
            elif session['mode']=='company_role':
                if action=='choosefirm':self.company_choice(chat_id,session)
                elif action.startswith('role') and action[4:].isdigit() and int(action[4:])<len(session['roles']):self.apply_company(chat_id,session,session['roles'][int(action[4:])])
            elif action == "edit" and session["mode"] == "review":
                session["mode"] = "edit_number"
                session["nonce"] = secrets.token_hex(4)
                self.send(chat_id, f"Tuzatmoqchi bo‘lgan maydon raqamini yozing (1–{len(self.fields)}).")
            elif action == "generate" and session["mode"] == "review":
                try:
                    self.bot.billing.reserve(chat_id,session['request_key'])
                    document = self.spec.make_for(chat_id,session['request_key'],session['answers']) if hasattr(self.spec,'make_for') else self.generator(session["answers"])
                    record=self.bot.archiver.finish(chat_id,document,self.filename,session,self.title,self.template_id,self.fields)
                except InsufficientFunds as error:
                    self.send(chat_id,str(error),[[{'text':'💳 Hisobim','callback_data':'wallet'},{'text':'Qayta tasdiqlash','callback_data':self.action(session,'generate')}]]);return True
                except Exception:
                    self.bot.billing.release(chat_id,session['request_key'])
                    self.send(chat_id, "Hujjatni yuborish tasdiqlanmadi. Avval Telegramdagi faylni tekshiring; qayta bosish dublikat yuborishi mumkin.")
                    return True
                self.sessions.pop(chat_id, None)
                status='Word hujjat yuborildi.' if record['delivery_state']=='delivered' else 'Yuborish tasdiqlanmadi. Telegramdagi faylni tekshiring; kerak bo‘lsa Hujjatlarim orqali qayta yuklang.'
                charge=self.bot.billing.reservation(chat_id,session['request_key'])
                payment=('\nBepul Word imkoniyatidan foydalanildi.' if charge and charge['kind']=='free' else '\n1 000 Ucoin hisobdan ayrildi.') if charge and charge['state']=='settled' else '\nHisobdan mablag‘ ayrilmadi.'
                if charge and charge['kind']=='special':payment='\nMaxsus bo‘lim hujjati bepul yaratildi.'
                self.send(chat_id,record['document_id']+'\nHujjat saqlandi. '+status+payment,[ [{'text':'📁 Hujjatlarim','callback_data':'history'},{'text':'💳 Hisobim','callback_data':'wallet'}] ])
            elif session["mode"] == "question":
                choices = self.fields[session["index"]].get("choices", [])
                if action == "back" and session["index"]:
                    previous=[i for i in range(session['index']) if self.fields[i]['id'] not in session.get('autofilled',set())]
                    if previous:session['index']=previous[-1];self.question(chat_id,session)
                elif action == "skip" and self.fields[session["index"]]["id"] in self.optional:
                    self.accept(chat_id, session, "-")
                elif self.is_lease and action in {"Kiradi", "Kirmaydi"} and self.fields[session["index"]]["id"] == "30":
                    self.accept(chat_id, session, action)
                elif action.startswith("pick") and action[4:].isdigit() and int(action[4:]) < len(choices):
                    self.accept(chat_id, session, choices[int(action[4:])])
            return True
        if session:
            if callback:
                self.send(chat_id, "To‘ldirishni tugating yoki /cancel orqali bekor qiling.")
            elif not value:
                self.send(chat_id, "Javobni matn ko‘rinishida yuboring.")
            elif session["mode"] == "edit_number":
                if not value.isascii() or not value.isdigit() or not 1 <= int(value) <= len(self.fields):
                    self.send(chat_id, f"1 dan {len(self.fields)} gacha maydon raqamini kiriting.")
                else:
                    session.update(index=int(value) - 1, editing=True, mode="question")
                    self.question(chat_id, session)
            elif session["mode"] == "question":
                self.accept(chat_id, session, value)
            else:
                self.send(chat_id, "Tasdiqlash yoki tuzatish tugmasini bosing.")
            return True
        return False
